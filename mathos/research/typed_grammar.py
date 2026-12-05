"""Durable, cost-fair enumeration of a reviewed many-sorted term grammar.

Terms are content-addressed DAG nodes. No fixed expression size or depth
ceiling. The constructors and variable sorts are reviewed policy, not
automatically invented axioms. Each generated proposition is unproved.
"""
import json

from remetheon.memory.theorem_memory import INIT_PROFILE,_contract,_digest,_json
from mathos.research.theorem_benchmark import negation

SORTS=("Nat","Bool","Prop")
SIGNATURES={
    "add":(("Nat","Nat"),"Nat"),
    "mul":(("Nat","Nat"),"Nat"),
    "nat_eq":(("Nat","Nat"),"Prop"),
    "nat_le":(("Nat","Nat"),"Prop"),
    "bool_eq":(("Bool","Bool"),"Prop"),
    "and":(("Prop","Prop"),"Prop"),
    "or":(("Prop","Prop"),"Prop"),
    "arrow":(("Prop","Prop"),"Prop"),
    "iff":(("Prop","Prop"),"Prop"),
    "not":(("Prop",),"Prop"),
}
CONSTANTS={"true":("Prop","True"),"false":("Prop","False"),
           "bool_true":("Bool","Bool.true"),"bool_false":("Bool","Bool.false")}


class Grammar:
    """A single-writer grammar using the theorem-memory database.

    One expansion inserts one new term, or advances a completed cost layer.
    Resumption skips existing terms rather than relying on volatile iterators.
    """
    def __init__(self,memory,name,variables,*,profile=INIT_PROFILE):
        if type(name) is not str or not name.strip():
            raise ValueError("project name required")
        if type(variables) is not list or any(type(s) is not str or s not in SORTS for s in variables):
            raise ValueError("invalid variable sorts")
        _contract(profile,{"nodes":[{"op":"const","name":"True"}],"root":0})
        self.memory,self.db,self.profile=memory,memory.db,profile
        self.variables=variables[:]
        self.project=_digest({"version":"typed-grammar/v1","name":name,
                              "variables":variables,"profile":profile})
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS grammar_project (
            id TEXT PRIMARY KEY, weight INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS grammar_term (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
            id TEXT NOT NULL, weight INTEGER NOT NULL, sort TEXT NOT NULL,
            body TEXT NOT NULL, UNIQUE(project,id)
        );
        CREATE INDEX IF NOT EXISTS grammar_layer
            ON grammar_term(project,weight,sort,seq);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO grammar_project(id) VALUES (?)",(self.project,))

    def _lookup(self,rid):
        row=self.db.execute("""SELECT weight,sort,body FROM grammar_term
            WHERE project=? AND id=?""",(self.project,rid)).fetchone()
        if row is None:
            raise ValueError("missing grammar term")
        w,s,raw=row
        b=json.loads(raw)
        if _digest(b)!=rid or type(w) is not int or w<1 or s not in SORTS:
            raise ValueError("corrupt grammar node")
        return w,s,b

    def _infer(self,b,children):
        if type(b) is not dict or type(b.get("op")) is not str:
            raise ValueError("invalid grammar term")
        op=b["op"]
        if op=="var" and set(b)=={"op","index"}:
            i=b["index"]
            if type(i) is not int or not 0<=i<len(self.variables):
                raise ValueError("invalid variable")
            return 1,self.variables[i]
        if op=="nat" and set(b)=={"op","value"}:
            n=b["value"]
            if type(n) is not int or n<0:
                raise ValueError("invalid Nat literal")
            return n+1,"Nat"
        if op in CONSTANTS and set(b)=={"op"}:
            return 1,CONSTANTS[op][0]
        if op not in SIGNATURES or set(b)!={"op","args"} or type(b["args"]) is not list:
            raise ValueError("unknown term constructor")
        inputs,output=SIGNATURES[op]
        if len(children)!=len(inputs) or tuple(s for w,s in children)!=inputs:
            raise ValueError("constructor argument sort mismatch")
        return 1+sum(w for w,s in children),output

    def _checked(self,root):
        """Iterative bottom-up DAG replay, including stored sort and cost."""
        done,active,order={},set(),[]
        stack=[(root,False)]
        while stack:
            rid,exit_=stack.pop()
            if rid in done:
                continue
            w,s,b=self._lookup(rid)
            args=b.get("args",[])
            if type(args) is not list or any(type(x) is not str for x in args):
                raise ValueError("invalid term children")
            if not exit_:
                if rid in active:
                    raise ValueError("cyclic grammar")
                active.add(rid)
                stack.append((rid,True))
                stack.extend((x,False) for x in reversed(args))
                continue
            if self._infer(b,[done[x][:2] for x in args])!=(w,s):
                raise ValueError("grammar sort or cost mismatch")
            active.remove(rid)
            done[rid]=(w,s,b)
            order.append(rid)
        return done,order

    def add(self,b):
        """Add a reviewed typed term; children must already exist and replay."""
        if type(b) is not dict:
            raise ValueError("invalid term")
        args=b.get("args",[])
        if type(args) is not list or any(type(x) is not str for x in args):
            raise ValueError("invalid children")
        w,s=self._infer(b,[self._checked(x)[0][x][:2] for x in args])
        rid=_digest(b)
        with self.db:
            self.db.execute("""INSERT OR IGNORE INTO grammar_term
                (project,id,weight,sort,body) VALUES (?,?,?,?,?)""",(self.project,rid,w,s,_json(b)))
        return rid

    def terms(self,weight,sort):
        for (rid,) in self.db.execute("""SELECT id FROM grammar_term
            WHERE project=? AND weight=? AND sort=? ORDER BY seq""",(self.project,weight,sort)):
            yield rid

    def _layer(self,w):
        if w==1:
            for i in range(len(self.variables)):
                yield {"op":"var","index":i}
            for op in CONSTANTS:
                yield {"op":op}
        yield {"op":"nat","value":w-1}
        for op,(inputs,_) in SIGNATURES.items():
            if len(inputs)==1 and w>=2:
                for a in self.terms(w-1,inputs[0]):
                    yield {"op":op,"args":[a]}
            elif len(inputs)==2:
                for i in range(1,w-1):
                    for a in self.terms(i,inputs[0]):
                        for b in self.terms(w-1-i,inputs[1]):
                            yield {"op":op,"args":[a,b]}

    def step(self):
        w=self.db.execute("SELECT weight FROM grammar_project WHERE id=?",(self.project,)).fetchone()[0]
        for body in self._layer(w):
            rid=_digest(body)
            if self.db.execute("SELECT 1 FROM grammar_term WHERE project=? AND id=?",
                               (self.project,rid)).fetchone():
                continue
            self.add(body)
            _,s,_=self._lookup(rid)
            return {"status":"generated","term":rid,"sort":s,"weight":w}
        with self.db:
            self.db.execute("UPDATE grammar_project SET weight=weight+1 WHERE id=?",(self.project,))
        return {"status":"layer_complete","weight":w}

    def graph(self,rid,*,negate=False):
        """Translate a generated proposition to its closed universal UMIR goal.

        Only variables actually reachable from the proposition are bound.
        Terms of other sorts cannot be passed as theorem goals.
        """
        done,order=self._checked(rid)
        if done[rid][1]!="Prop":
            raise ValueError("only Prop terms can become theorem obligations")
        nodes,refs,used=[],{},set()
        def emit(op,**kw):
            nodes.append({"op":op,**kw})
            return len(nodes)-1
        for x in order:
            _,_,b=done[x]
            op=b["op"]
            args=[refs[y] for y in b.get("args",[])]
            if op=="var":
                used.add(b["index"])
                i=emit("var",binder=b["index"])
            elif op=="nat":
                i=emit("nat",value=b["value"])
            elif op in CONSTANTS:
                i=emit("const",name=CONSTANTS[op][1])
            elif op in ("add","mul","nat_le"):
                fn=emit("const",name={"add":"Nat.add","mul":"Nat.mul","nat_le":"LE.le"}[op])
                i=emit("app",fn=fn,args=args)
            elif op in ("nat_eq","bool_eq"):
                i=emit("eq",left=args[0],right=args[1])
            elif op=="not":
                i=emit("not",arg=args[0])
            else:
                i=emit(op,left=args[0],right=args[1])
            refs[x]=i
        root=refs[rid]
        for j in sorted(used,reverse=True):
            s=self.variables[j]
            dom=emit("prop") if s=="Prop" else emit("const",name=s)
            root=emit("forall",binder=j,domain=dom,body=root)
        g={"nodes":nodes,"root":root}
        if negate:
            g=negation(g)
        _contract(self.profile,g)
        return g

    def run(self,work_budget=None):
        if work_budget is not None and (type(work_budget) is not int or work_budget<0):
            raise ValueError("invalid work budget")
        count=0
        while work_budget is None or count<work_budget:
            yield self.step()
            count+=1
