"""Implicit algebraic moves in guarded quantified real games.

For each move certify totality on every reachable prefix and require
terminal correctness for all values satisfying the chosen relation.
No uniqueness or unproved choice of a particular root is assumed.
"""
from fractions import Fraction as Q
from itertools import count, product
from remetheon.memory import kernel_algebraic as ka
from remetheon.memory import kernel_parameter_witnesses as k
from remetheon.memory import mathlib_adapter as ml
from mathos.research import navier_stokes_polynomial_lyapunov as p
from mathos.research import semialgebraic_certificates as s
from mathos.research import parameter_real_qe as qe


def _var(n,i):
    return {p._monomial(n,(i,)):Q(1)}


def _sub(f,g):
    return p.add(f,p.scale(g,-1))


def _move(spec,n):
    """Return prefix requirements and graph constraints, all >=0 or =0."""
    if type(spec) is not dict:
        raise ValueError("move descriptor required")
    kind=spec.get("kind")
    y=_var(n+1,n)
    if kind=="polynomial" and set(spec)=={"kind","value"}:
        w=p.read(spec["value"],n)
        return [],[(_sub(y,k._pad(w,1)),"=")]
    if kind=="sqrt" and set(spec)=={"kind","radicand"}:
        f=p.read(spec["radicand"],n)
        return [(f,">=")],[(y,">="),(_sub(p.power(y,2,n+1),k._pad(f,1)),"=")]
    if kind=="root" and set(spec)=={"kind","polynomial","lower","upper"}:
        f=p.read(spec["polynomial"],n+1)
        l,r=p.read(spec["lower"],n),p.read(spec["upper"],n)
        if not any(e[-1] for e in f):
            raise ValueError("root equation must depend on its new coordinate")
        x=[_var(n,i) for i in range(n)]
        fl=k._substitute(f,x+[l],n)
        fr=k._substitute(f,x+[r],n)
        return [(_sub(r,l),">="),(fl,"<="),(fr,">=")],[
            (_sub(y,k._pad(l,1)),">="),(_sub(k._pad(r,1),y),">="),(f,"=")]
    raise ValueError("invalid algebraic move")


def _problem(free,quantifiers,polynomials,formula,guards,guard_formula,truth):
    if (type(free) is not int or free<0 or type(quantifiers) is not list or
            not quantifiers or any(q not in ("exists","forall") for q in quantifiers)
            or type(truth) is not bool):
        raise ValueError("invalid quantified game")
    fs=k._input(free+len(quantifiers),polynomials,formula,[])
    gs=k._input(free,guards,guard_formula,[])
    return fs,gs,"exists" if truth else "forall"


def _task(n,prefix,extra,formula,truth=True):
    # prefix is a conjunction of (polynomial, relation) pairs.
    fs=[f for f,_ in prefix]+extra
    A=[[ [i,r] for i,(_,r) in enumerate(prefix)]]
    B=[[[j+len(prefix),r] for j,r in c] for c in formula]
    if not truth:
        A=[A[0]+c for c in B]
        B=[]
    return dict(dimension=n,polynomials=[p.rows(f) for f in fs],antecedent=A,consequent=B)


def _plan(free,quantifiers,fs,formula,gs,guard,truth,owner,moves):
    if type(moves) is not list or len(moves)!=quantifiers.count(owner):
        raise ValueError("one descriptor per winning move required")
    prefix=[(gs[j],r) for j,r in guard]
    records=[]
    cursor=0
    for i,q in enumerate(quantifiers):
        n=free+i
        old=prefix
        prefix=[(k._pad(f,1),r) for f,r in old]
        if q!=owner:
            records.append(None)
            continue
        spec=moves[cursor]
        cursor+=1
        requirements,relations=_move(spec,n)
        task=_task(n,old,[f for f,r in requirements],
                   [[[i,r] for i,(_,r) in enumerate(requirements)]])
        prefix+=relations
        records.append(dict(spec=spec,requirements=requirements,relations=relations,
                            prefix=old,task=task))
    terminal=_task(free+len(quantifiers),prefix,fs,formula,truth)
    return records,terminal,prefix


def obligations(free,quantifiers,polynomials,formula,guards,guard_formula,truth,moves):
    fs,gs,owner=_problem(free,quantifiers,polynomials,formula,guards,guard_formula,truth)
    if type(moves) is not list or len(moves)!=len(guard_formula):
        raise ValueError("one move table per guard clause required")
    out=[]
    for guard,table in zip(guard_formula,moves):
        records,terminal,_=_plan(free,quantifiers,fs,formula,gs,guard,truth,owner,table)
        out.append([r["task"] for r in records if r is not None]+[terminal])
    return out


def _rel(f,r,variables):
    return k._atom(k._render(f,variables),r)


def _conj(pairs,variables):
    return k._and([_rel(f,r,variables) for f,r in pairs])


def _call(name,variables):
    return name+"".join(" ("+v+")" for v in variables)


def _lemma(name,task,cert):
    g,proof=k.implication(**task,certificates=cert)
    lines=proof.splitlines()
    return ["have "+name+" : "+ml.contract(g)["goal"]+" := "+lines[0]]+lines[1:]


def _root_move(record,variables,name,index,lemma):
    n=len(variables)
    spec=record["spec"]
    kind=spec["kind"]
    req=record["requirements"]
    prefix=record["prefix"]
    result=[]
    suff=str(index)
    # The conjunction is assembled from original guard and previously
    # established graph facts. It is a single-clause DNF.
    result+=["have pre"+suff+" : ("+_conj(prefix,variables)+" ∨ False) := by tauto",
             "have req"+suff+" := "+_call(lemma,variables)+" pre"+suff]
    if req:
        result+=["have required"+suff+" : "+_conj(req,variables)+" := by tauto"]
    hs=["required"+suff+".2"*i+".1" for i in range(len(req))]
    raw=[]
    if kind=="polynomial":
        w=k._render(p.read(spec["value"],n),variables)
        result+=["let "+name+" : ℝ := "+w]
        raw=[(name+" - "+w,"=","by dsimp ["+name+"]; ring")]
    elif kind=="sqrt":
        f=k._render(p.read(spec["radicand"],n),variables)
        result+=["let "+name+" : ℝ := Real.sqrt "+f]
        raw=[(name,">=","Real.sqrt_nonneg "+f),
             ("("+name+")^2 - "+f,"=","by exact sub_eq_zero.mpr (Real.sq_sqrt "+hs[0]+")")]
    else:
        l,r=[k._render(p.read(spec[j],n),variables) for j in ("lower","upper")]
        f=p.read(spec["polynomial"],n+1)
        F="fun t : ℝ => "+k._render(f,variables+["t"])
        result+=["let fun"+suff+" : ℝ → ℝ := "+F,
                 "have cont"+suff+" : Continuous fun"+suff+" := by dsimp [fun"+suff+"]; fun_prop",
                 "have ordered"+suff+" : "+l+" ≤ "+r+" := by",
                 "  have he : "+k._render(req[0][0],variables)+" = "+r+" - "+l+" := by ring",
                 "  have h := "+hs[0],"  rw [he] at h","  exact sub_nonneg.mp h"]
        for i,endpoint,rel in [(1,l,"<="),(2,r,">=")]:
            fn="fun"+suff+" "+endpoint
            result+=["have end"+suff+"_"+str(i)+" : "+_atom_raw(fn,rel)+" := by",
                     "  have he : "+k._render(req[i][0],variables)+" = "+fn+" := by dsimp [fun"+suff+"]; ring",
                     "  have h := "+hs[i],"  rwa [he] at h"]
        result+=["have mem"+suff+" : (0 : ℝ) ∈ fun"+suff+" '' Set.Icc "+l+" "+r+" := by",
                 "  exact intermediate_value_Icc ordered"+suff+" cont"+suff+".continuousOn ⟨end"+suff+"_1,end"+suff+"_2⟩",
                 "obtain ⟨"+name+", bounds"+suff+", zero"+suff+"⟩ := mem"+suff]
        raw=[(name+" - "+l,">=","sub_nonneg.mpr bounds"+suff+".1"),
             (r+" - "+name,">=","sub_nonneg.mpr bounds"+suff+".2"),
             (k._render(f,variables+[name]),"=","zero"+suff)]
    for i,((f,rel),(expr,_,proof)) in enumerate(zip(record["relations"],raw)):
        result+=["have fact"+suff+"_"+str(i)+" : "+_rel(f,rel,variables+[name])+" := by",
                 "  have he : "+k._render(f,variables+[name])+" = "+expr+" := by ring",
                 "  rw [he]","  exact "+proof]
    return result


def _atom_raw(text,rel):
    return k._atom("("+text+")",rel)


def translate(recipe):
    keys={"version","free","quantifiers","polynomials","formula","guards",
          "guard_formula","truth","moves","certificates"}
    if type(recipe) is not dict or set(recipe)!=keys or recipe["version"]!="implicit-root-strategy/v1":
        raise ValueError("invalid implicit strategy recipe")
    data={k:v for k,v in recipe.items() if k not in ("version","certificates")}
    tasks=obligations(**data)
    certs=recipe["certificates"]
    if type(certs) is not list or len(certs)!=len(tasks):
        raise ValueError("one proof package per guard clause required")
    free,q,phi,truth=[recipe[j] for j in ("free","quantifiers","formula","truth")]
    guards=recipe["guard_formula"]
    fs,gs,owner=_problem(free,q,recipe["polynomials"],phi,recipe["guards"],guards,truth)
    G=ka._Graph(free+len(q))
    root=k._formula(G,fs,phi)
    for j in reversed(range(len(q))):
        root=G.node(q[j],binder=free+j,domain=G.real,body=root)
    if not truth:
        root=G.node("not",arg=root)
    root=G.node("arrow",left=k._formula(G,gs,guards),right=root)
    for j in reversed(range(free)):
        root=G.node("forall",binder=j,domain=G.real,body=root)
    graph={"nodes":G.nodes,"root":root}
    steps=["classical"]
    for i,(group,proofs) in enumerate(zip(tasks,certs)):
        if type(proofs) is not list or len(proofs)!=len(group):
            raise ValueError("missing totality or terminal certificate")
        for j,(task,c) in enumerate(zip(group,proofs)):
            steps+=_lemma("lemma"+str(i)+"_"+str(j),task,c)
    params=["v"+str(i) for i in range(free)]
    steps+=["intro "+" ".join(params+["hg"])]
    for i,(guard,moves) in enumerate(zip(guards,recipe["moves"])):
        records,_,prefix=_plan(free,q,fs,phi,gs,guard,truth,owner,moves)
        variables=params[:]
        branch=[]
        hgame="hgame"
        j=0
        if not truth:
            branch.append("intro hgame")
        for index,(quantifier,record) in enumerate(zip(q,records)):
            name="move"+str(index)
            if quantifier==owner:
                branch+=_root_move(record,variables,name,index,"lemma"+str(i)+"_"+str(j))
                j+=1
                if truth:
                    branch+=["refine ⟨"+name+", ?_⟩"]
                else:
                    next_h="game"+str(index)
                    branch+=["have "+next_h+" := "+hgame+" "+name]
                    hgame=next_h
            elif truth:
                branch+=["intro "+name]
            else:
                next_h="game"+str(index)
                branch+=["obtain ⟨"+name+", "+next_h+"⟩ := "+hgame]
                hgame=next_h
            variables.append(name)
        call=_call("lemma"+str(i)+"_"+str(j),variables)
        branch+=["exact "+call+" (by tauto)"]
        steps+=["rcases hg with hc | hg","· "+branch[0]]+k._indent(branch[1:])
    steps+=["exact hg.elim"]
    return graph,"by\n  "+"\n  ".join(steps)


def propose_regions(polynomials,formula,free,quantifiers,bits=8):
    """Computational CAD hints only. Neither side is kernel admitted here."""
    c=qe.eliminate(polynomials,formula,free,quantifiers,bits)
    if not qe.verify(polynomials,formula,free,quantifiers,bits,c):
        raise ArithmeticError("parameter CAD replay failed")
    return {"guards":c["output_polynomials"],
            "positive":[r["condition"] for r in c["regions"] if r["truth"]],
            "negative":[r["condition"] for r in c["regions"] if not r["truth"]],
            "evidence":c,"assurance":"domain_replayed_not_kernel"}


def _hints(fs,phi,n):
    zero=[]
    one=p.rows({(0,)*n:Q(1)})
    choices=[]
    for clause in phi:
        for j,rel in clause:
            if rel!="=":
                continue
            f=fs[j]
            if any(any(k[n+1:]) for k in f):
                continue
            local={k[:n+1]:z for k,z in f.items()}
            coeff={}
            for k,z in local.items():
                coeff.setdefault(k[-1],{})[k[:-1]]=z
            const=coeff.get(0,{})
            # Explicit square/linear equations give exact witness hints.
            for degree,kind,key in [(2,"sqrt","radicand"),(1,"polynomial","value")]:
                lead=coeff.get(degree,{})
                if set(coeff)<= {0,degree} and set(lead)=={(0,)*n}:
                    value=p.rows(p.scale(const,-1/lead[(0,)*n]))
                    desc={"kind":kind,key:value}
                    if desc not in choices:
                        choices.append(desc)
            if any(k[-1] for k in local):
                for sign in (1,-1):
                    desc={"kind":"root","polynomial":p.rows(p.scale(local,sign)),
                          "lower":zero,"upper":one}
                    if desc not in choices:
                        choices.append(desc)
    choices.append({"kind":"polynomial","value":zero})
    return choices


def candidates(free,quantifiers,polynomials,formula,guards,guard_formula,truth):
    """Finite hints then unbounded rational polynomial relation enumeration.

    The general enumeration includes arbitrary polynomial endpoints,
    radicands and oriented root equations; no fixed degree/height cap.
    """
    fs,_,owner=_problem(free,quantifiers,polynomials,formula,guards,guard_formula,truth)
    dims=[free+i for i,q in enumerate(quantifiers) if q==owner]
    slots=len(dims)
    if not slots or not guard_formula:
        yield [[] for _ in guard_formula]
        return
    import json
    seen=set()
    def tables(rows):
        for row in rows:
            table=[list(row[i:i+slots]) for i in range(0,len(row),slots)]
            key=json.dumps(table,sort_keys=True,separators=(",",":"))
            if key not in seen:
                seen.add(key)
                yield table
    yield from tables(product(*([_hints(fs,formula,n) for n in dims]*len(guard_formula))))
    def polys(n,h):
        keys=list(s.monomials(n,h))
        seen=set()
        for den in range(1,h+1):
            for nums in product(range(-h,h+1),repeat=len(keys)):
                f=tuple((tuple(k),Q(z,den)) for k,z in zip(keys,nums) if z)
                if f not in seen:
                    seen.add(f)
                    yield p.rows(dict(f))
    for h in count(1):
        def moves(n):
            for f in polys(n,h):
                yield {"kind":"polynomial","value":f}
                yield {"kind":"sqrt","radicand":f}
            for f in polys(n+1,h):
                if any(t["powers"][-1] for t in f):
                    for l in polys(n,h):
                        for r in polys(n,h):
                            yield {"kind":"root","polynomial":f,"lower":l,"upper":r}
        # Dovetail by finite height shells. Enumerating a shell can
        # be expensive; no mathematical completeness beyond this fragment.
        # Stream the Cartesian product without materializing its pools.
        dimensions=dims*len(guard_formula)
        def rows():
            stack=[iter(moves(dimensions[0]))]
            prefix=[]
            while stack:
                v=next(stack[-1],None)
                if v is None:
                    stack.pop()
                    if prefix:
                        prefix.pop()
                elif len(stack)==len(dimensions):
                    yield tuple(prefix+[v])
                else:
                    prefix.append(v)
                    stack.append(iter(moves(dimensions[len(prefix)])))
        yield from tables(rows())


def _quotient(f,g,n):
    """Exact single-divisor polynomial division; None on a nonzero remainder."""
    if not g:
        return None
    lead=max(g)
    out={}
    while f:
        key=max(f)
        if any(a<b for a,b in zip(key,lead)):
            return None
        term={tuple(a-b for a,b in zip(key,lead)):f[key]/g[lead]}
        out=p.add(out,term)
        f=_sub(f,p.mul(term,g))
    return out


def quick_refutation(o):
    """Try cheap exact contradictions before the general fair hierarchy.

    These are hints only; a missed pattern does not refute infeasibility.
    """
    n=o["dimension"]
    g=[p.read(f,n) for f in o["inequalities"]]
    h=[p.read(f,n) for f in o["equalities"]]
    one={(0,)*n:Q(1)}
    def cert(blocks,terms):
        c=s.certificate(n,o["inequalities"],o["equalities"],o["target"],blocks,
                        [p.rows(f) for f in terms])
        if c["status"]!="infeasible":
            raise ArithmeticError("quick refutation identity failed")
        return c
    for j,f in enumerate(h):
        if set(f)==set(one):
            terms=[{} for _ in h]
            terms[j]=p.scale(one,-1/f[(0,)*n])
            return cert([],terms)
    for i,f in enumerate(g):
        if set(f)==set(one) and f[(0,)*n]<0:
            return cert([{"constraints":[i],"monomials":[[0]*n],"gram":[[-1/f[(0,)*n]]]}],
                        [{} for _ in h])
    for j,f in enumerate(h):
        shifted=p.add(f,one)
        for i,t in enumerate(h):
            if i==j:
                continue
            q=_quotient(shifted,t,n)
            if q is not None:
                terms=[{} for _ in h]
                terms[j]=one
                terms[i]=p.scale(q,-1)
                return cert([],terms)
        # E.g. g>=0 but -g*t=1 with t>=0.
        from itertools import combinations
        for size in (1,2):
            for indices in combinations(range(len(g)),size):
                v=one
                for i in indices:
                    v=p.mul(v,g[i])
                if not v:
                    continue
                q=_quotient(p.scale(shifted,-1),v,n)
                if q and set(q)==set(one) and q[(0,)*n]>0:
                    terms=[{} for _ in h]
                    terms[j]=one
                    return cert([{"constraints":list(indices),"monomials":[[0]*n],
                                  "gram":[[q[(0,)*n]]]}],terms)
    # Equality + inverse equation + a nonnegative multiplier times
    # an exact monomial square. This cheaply refutes, for example,
    # y²=x with x<0, without a high-dimensional Gram enumeration.
    for j,f in enumerate(h):
        shifted=p.add(f,one)
        for i,t in enumerate(h):
            if i==j:
                continue
            for gi,v in enumerate(g):
                if not v:
                    continue
                for sign in (1,-1):
                    q=_quotient(_sub(p.scale(p.mul(v,t),sign),shifted),v,n)
                    if not q or len(q)!=1:
                        continue
                    key,w=next(iter(q.items()))
                    if w<=0 or any(e%2 for e in key):
                        continue
                    terms=[{} for _ in h]
                    terms[j]=one
                    terms[i]=p.scale(v,-sign)
                    return cert([{"constraints":[gi],"monomials":[[e//2 for e in key]],
                                  "gram":[[w]]}],terms)
    return None


def _search(task):
    obs=list(k.obligations(**task))
    quick=[quick_refutation(o) for o in obs]
    if all(c is not None for c in quick):
        yield {"status":"certificates_found","certificates":quick}
        return
    yield from k.search(**task)


def discover(free,quantifiers,polynomials,formula,guards,guard_formula,truth):
    data=dict(free=free,quantifiers=quantifiers,polynomials=polynomials,formula=formula,
              guards=guards,guard_formula=guard_formula,truth=truth)
    source=iter(candidates(**data))
    active=[]
    for stage in count():
        w=next(source,None)
        if w is not None:
            groups=obligations(**data,moves=w)
            jobs=[((i,j),_search(t)) for i,g in enumerate(groups) for j,t in enumerate(g)]
            active.append((stage,w,groups,jobs,{}))
            yield {"status":"candidate","candidate":stage,"moves":w}
        remaining=[]
        for cid,moves,groups,jobs,found in active:
            pending=[]
            for ij,it in jobs:
                event=next(it,None)
                if event is None:
                    continue
                if event.get("status")=="certificates_found":
                    found[ij]=event["certificates"]
                else:
                    pending.append((ij,it))
                yield {"status":"obligation_search","candidate":cid,"task":list(ij),"attempt":event}
            if len(found)==sum(map(len,groups)):
                recipe={"version":"implicit-root-strategy/v1",**data,"moves":moves,
                        "certificates":[[found[i,j] for j in range(len(g))] for i,g in enumerate(groups)]}
                translate(recipe)
                yield {"status":"recipe_found","recipe":recipe}
                return
            if pending:
                remaining.append((cid,moves,groups,pending,found))
        active=remaining
        if w is None and not active:
            return


def admit(memory,recipe):
    from remetheon.memory.theorem_memory import MATHLIB_PROFILE
    graph,_=translate(recipe)
    return memory.admit(graph,{"kind":"implicit_root_strategy","certificate":recipe},profile=MATHLIB_PROFILE)
