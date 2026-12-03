"""Conservative first-order type inference for a reviewed UMIR fragment.

Types are arena DAGs with fresh metavariables, unification and occurs
checks. This is a proposal/filter, not Lean elaboration or proof.
No implicit coercions, dependent domains, typeclasses or universe solver.
"""
from remetheon.memory.theorem_memory import INIT_PROFILE, MATHLIB_PROFILE, _contract, _digest, ReplayFailure
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError

_BASE={"Nat","Int","Bool","Unit"}
_MATH={"Rat","Real","Complex"}
_CONSTRUCTORS={"List":1,"Option":1,"Prod":2,"Sum":2}


class Unsupported(ValueError):
    pass


class Conflict(ValueError):
    pass


class Types:
    def __init__(self):
        self.nodes=[]
        self.bound={}

    def node(self,tag,name="",args=()):
        charge_work(1+len(args))
        self.nodes.append((tag,name,tuple(args)))
        return len(self.nodes)-1

    def atom(self,name):
        return self.node("atom",name)

    def meta(self):
        return self.node("meta")

    def arrow(self,a,b):
        return self.node("arrow",args=(a,b))

    def con(self,name,*args):
        return self.node("constructor",name,args)

    def root(self,i):
        trail=[]
        while i in self.bound:
            charge_work(1)
            trail.append(i)
            i=self.bound[i]
        for j in trail:
            self.bound[j]=i
        return i

    def _bind(self,m,t):
        pending=[t]
        seen=set()
        while pending:
            charge_work(1)
            i=self.root(pending.pop())
            if i==m:
                raise Conflict("occurs check")
            if i not in seen:
                seen.add(i)
                pending.extend(self.nodes[i][2])
        self.bound[m]=t

    def unify(self,a,b):
        pending=[(a,b)]
        seen=set()
        while pending:
            charge_work(1)
            a,b=map(self.root,pending.pop())
            if a==b or (a,b) in seen:
                continue
            seen.add((a,b))
            x,y=self.nodes[a],self.nodes[b]
            if x[0]=="meta":
                self._bind(a,b)
            elif y[0]=="meta":
                self._bind(b,a)
            elif x[:2]!=y[:2] or len(x[2])!=len(y[2]):
                raise Conflict("incompatible simple types")
            else:
                pending.extend(zip(x[2],y[2]))

    def signature(self,name,profile):
        atoms=_BASE|(_MATH if profile==MATHLIB_PROFILE else set())
        if name in atoms or name in _CONSTRUCTORS:
            result=self.atom("Type0")
            for _ in range(_CONSTRUCTORS.get(name,0)):
                result=self.arrow(self.atom("Type0"),result)
            return result
        if name in ("True","False"):
            return self.atom("Prop")
        if name=="Nat.zero":
            return self.atom("Nat")
        if name in ("Bool.true","Bool.false"):
            return self.atom("Bool")
        if name in ("Nat.succ","Nat.add","Nat.mul","Nat.le","Nat.lt","Int.add","Int.mul"):
            a=self.atom(name.split(".")[0])
            result=self.atom("Prop") if name in ("Nat.le","Nat.lt") else a
            if name!="Nat.succ":
                result=self.arrow(a,result)
            return self.arrow(a,result)
        if name=="id":
            a=self.meta()
            return self.arrow(a,a)
        if name=="List.nil":
            return self.con("List",self.meta())
        if name=="List.cons":
            a=self.meta()
            xs=self.con("List",a)
            return self.arrow(a,self.arrow(xs,xs))
        if name=="Prod.mk":
            a,b=self.meta(),self.meta()
            return self.arrow(a,self.arrow(b,self.con("Prod",a,b)))
        raise Unsupported("constant outside reviewed inference signatures")

    def static(self,nodes,root,profile):
        """Read explicit closed simple type syntax, not a dependent telescope."""
        atoms=_BASE|(_MATH if profile==MATHLIB_PROFILE else set())
        done={}
        pending=[(root,False)]
        while pending:
            i,finish=pending.pop()
            if i in done:
                continue
            charge_work(1)
            n=nodes[i]
            op=n["op"]
            if op=="const" and n["name"] in atoms:
                done[i]=self.atom(n["name"])
            elif op=="prop":
                done[i]=self.atom("Prop")
            elif op=="arrow" or (op=="app" and nodes[n["fn"]]["op"]=="const"
                                  and nodes[n["fn"]]["name"] in _CONSTRUCTORS
                                  and len(n["args"])==_CONSTRUCTORS[nodes[n["fn"]]["name"]]):
                refs=[n["left"],n["right"]] if op=="arrow" else n["args"]
                if not finish:
                    pending.append((i,True))
                    pending.extend((j,False) for j in reversed(refs))
                else:
                    args=[done[j] for j in refs]
                    done[i]=self.arrow(*args) if op=="arrow" else self.con(nodes[n["fn"]]["name"],*args)
            else:
                raise Unsupported("domain is not a closed simple type")
        return done[root]

    def export(self,root):
        done={}
        out=[]
        pending=[(root,False)]
        while pending:
            i,finish=pending.pop()
            i=self.root(i)
            if i in done:
                continue
            charge_work(1)
            tag,name,children=self.nodes[i]
            if not finish and children:
                pending.append((i,True))
                pending.extend((c,False) for c in reversed(children))
                continue
            row={"op":tag}
            if name:
                row["name"]=name
            if children:
                row["args"]=[done[self.root(c)] for c in children]
            done[i]=len(out)
            out.append(row)
        return {"nodes":out,"root":done[self.root(root)]}


def _infer(types,graph,profile):
    # Each rendered occurrence receives fresh implicit type variables.
    # A shared syntax node is not automatically a shared metavariable.
    nodes=graph["nodes"]
    tasks=[("visit",graph["root"],())]
    values=[]
    while tasks:
        charge_work(1)
        action,i,env,*extra=tasks.pop()
        n=nodes[i]
        op=n["op"]
        if action=="visit":
            if op=="nat":
                values.append(types.atom("Nat"))
            elif op=="const":
                values.append(types.signature(n["name"],profile))
            elif op=="prop":
                values.append(types.atom("Type0"))
            elif op=="type" and n["level"]==0:
                values.append(types.atom("Type1"))
            elif op=="var":
                for binder,t in reversed(env):
                    charge_work(1)
                    if binder==n["binder"]:
                        values.append(t)
                        break
                else:
                    raise Conflict("unbound variable")
            elif op in ("lambda","forall","exists"):
                t=types.static(nodes,n["domain"],profile)
                tasks.append(("binder",i,env,t))
                tasks.append(("visit",n["body"],env+((n["binder"],t),)))
            elif op=="ascribe":
                t=types.static(nodes,n["right"],profile)
                tasks.append(("annotation",i,env,t))
                tasks.append(("visit",n["left"],env))
            elif op=="arrow":
                try:
                    types.static(nodes,i,profile)
                except Unsupported:
                    tasks.append(("combine",i,env,2))
                    tasks.extend(("visit",j,env) for j in (n["right"],n["left"]))
                else:
                    values.append(types.atom("Type0"))
            elif op in ("app","eq","and","or","iff","not"):
                refs=([n["fn"],*n["args"]] if op=="app" else
                      [n["arg"]] if op=="not" else [n["left"],n["right"]])
                tasks.append(("combine",i,env,len(refs)))
                tasks.extend(("visit",j,env) for j in reversed(refs))
            else:
                raise Unsupported("expression outside reviewed inference fragment")
        elif action=="binder":
            t=extra[0]
            body=values.pop()
            if op=="lambda":
                values.append(types.arrow(t,body))
            else:
                types.unify(body,types.atom("Prop"))
                values.append(types.atom("Prop"))
        elif action=="annotation":
            t=extra[0]
            types.unify(values.pop(),t)
            values.append(t)
        else:
            count=extra[0]
            args=values[-count:]
            del values[-count:]
            if op=="app":
                fn=args[0]
                for arg in args[1:]:
                    result=types.meta()
                    types.unify(fn,types.arrow(arg,result))
                    fn=result
                values.append(fn)
            elif op=="eq":
                types.unify(*args)
                values.append(types.atom("Prop"))
            else:
                for arg in args:
                    types.unify(arg,types.atom("Prop"))
                values.append(types.atom("Prop"))
    if len(values)!=1:
        raise Conflict("invalid inference stack")
    return values[0]


def _run(graph,profile,expected=None):
    claim=_contract(profile,graph)
    arena=Types()
    root=_infer(arena,graph,profile)
    if expected is not None:
        _contract(profile,expected)
        arena.unify(root,arena.static(expected["nodes"],expected["root"],profile))
    output=arena.export(root)
    unresolved=sum(1 for i,n in enumerate(arena.nodes)
                   if n[0]=="meta" and arena.root(i)==i)
    return {"status":"ambiguous" if unresolved else "inferred",
            "expression":claim["id"],"type":output,"unresolved_variables":unresolved,
            "assurance":"structural_type_proposal_not_kernel"}


def infer(graph,*,profile=INIT_PROFILE,expected=None,work_cap):
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as allowance:
        try:
            result=_run(graph,profile,expected)
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except Unsupported as exc:
            result={"status":"unsupported","reason":str(exc)}
        except Conflict as exc:
            result={"status":"fragment_conflict","reason":str(exc)}
        except (ValueError,KeyError,TypeError,IndexError) as exc:
            result={"status":"invalid","reason":str(exc)}
        usage=allowance.snapshot()
    return {**result,"usage":usage}


def specialize_typed(memory,target,source,*,profile=INIT_PROFILE,work_cap,check_cap):
    """Filter syntactic schema matches by closed simple argument domains.

    Unsupported/dependent candidates are not mathematical rejections.
    Only a fresh native theorem specialization/replay counts as proved.
    """
    from remetheon.memory.theorem_schema import match_schema
    from remetheon.memory.proof_discovery import subgraph
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
        try:
            record=memory._load(source)
            if record["profile"]!=profile:
                raise Unsupported("cross-profile schema")
            schema=record["graph"]
            args=match_schema(schema,target,profile=profile)
            if not args:
                result={"status":"unresolved","reason":"no structural match"}
            else:
                cursor=schema["root"]
                types=[]
                for arg in args:
                    charge_work(1)
                    n=schema["nodes"][cursor]
                    domain=subgraph(schema,n["domain"])
                    proposal=_run(arg,profile,domain)
                    if proposal["status"]!="inferred":
                        raise Unsupported("argument type remains ambiguous")
                    types.append(proposal["type"])
                    cursor=n["body"]
                rid=memory.specialize(target,source,args,profile=profile)
                checked=memory.replay(rid)
                expected=_contract(profile,target)
                if any(checked["evidence"].get(k)!=v for k,v in expected.items()):
                    raise ValueError("specialized goal mismatch")
                result={"status":"proved","proof":rid,"schema":source,
                        "goal":expected["id"],"argument_types":types}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except ReplayFailure as exc:
            result={"status":"deferred","reason":"checker_"+str(exc.report.get("status","unknown"))}
        except (ValueError,KeyError,TypeError,IndexError) as exc:
            result={"status":"unresolved","reason":str(exc)}
        usage=allowance.snapshot()
    return {**result,"usage":usage}
