"""Kernel-checked inline mathematical definitions and dependent inhabitants.

A definition is a closed UMIR term with an explicit type. It is not a
new axiom, trusted constant or Lean environment mutation. Type checking
uses a reflexive equality of the type-ascribed term; only the pinned
kernel can admit that evidence.
"""
import json

from remetheon.memory.theorem_memory import (
    INIT_PROFILE, ReplayFailure, _append, _contract, _digest, _json,
)
from remetheon.memory.proof_discovery import subgraph


def _emit(nodes,op,**kw):
    nodes.append({"op":op,**kw})
    return len(nodes)-1


def _graph(nodes,root):
    return {"nodes":nodes,"root":root}


def typed_witness(typ,term,*,profile=INIT_PROFILE):
    """Return an exact type-checking goal and explicit reflexivity term."""
    _contract(profile,typ)
    _contract(profile,term)
    nodes=[]
    t=_append(nodes,typ)
    v=_append(nodes,term)
    a=_emit(nodes,"ascribe",left=v,right=t)
    eq=_emit(nodes,"eq",left=a,right=a)
    goal=_graph(nodes[:],eq)
    fn=_emit(nodes,"const",name="Eq.refl")
    proof=_graph(nodes,_emit(nodes,"app",fn=fn,args=[a]))
    _contract(profile,goal)
    _contract(profile,proof)
    return goal,proof


class DefinitionLibrary:
    """Persistent, immutable checked aliases, scoped to one formal profile."""
    def __init__(self,memory,*,profile=INIT_PROFILE):
        self.memory,self.db,self.profile=memory,memory.db,profile
        _contract(profile,{"nodes":[{"op":"const","name":"True"}],"root":0})
        self.db.execute("""CREATE TABLE IF NOT EXISTS mathematical_definition (
            id TEXT PRIMARY KEY, profile TEXT NOT NULL, body TEXT NOT NULL,
            proof TEXT NOT NULL REFERENCES theorem_record(id))""")
        self.db.commit()

    def define(self,name,typ,term):
        if type(name) is not str or not name.strip():
            raise ValueError("nonempty definition name required")
        body=json.loads(_json({"version":"inline-definition/v1","name":name,
                               "profile":self.profile,"type":typ,"term":term}))
        goal,proof=typed_witness(body["type"],body["term"],profile=self.profile)
        rid=self.memory.admit(goal,{"kind":"term","term":proof},profile=self.profile)
        did=_digest(body)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO mathematical_definition VALUES (?,?,?,?)",
                            (did,self.profile,_json(body),rid))
        self.replay(did)
        return did

    def replay(self,did):
        row=self.db.execute("SELECT body,proof FROM mathematical_definition WHERE id=? AND profile=?",
                            (did,self.profile)).fetchone()
        if row is None:
            raise ValueError("unknown definition")
        body,proof=json.loads(row[0]),row[1]
        if (set(body)!={"version","name","profile","type","term"} or
                body["version"]!="inline-definition/v1" or body["profile"]!=self.profile
                or _digest(body)!=did):
            raise ValueError("definition identity mismatch")
        goal,term=typed_witness(body["type"],body["term"],profile=self.profile)
        item=self.memory.replay(proof)
        if (item["record"]["profile"]!=self.profile or
                item["record"]["graph"]!=goal or
                item["record"]["recipe"]!={"kind":"term","term":term}):
            raise ValueError("wrong definition witness")
        return {"id":did,"definition":body,"proof":proof}

    def expression(self,did):
        """Inline a replayed, explicitly typed definition as data."""
        d=self.replay(did)["definition"]
        nodes=[]
        typ=_append(nodes,d["type"])
        term=_append(nodes,d["term"])
        return _graph(nodes,_emit(nodes,"ascribe",left=term,right=typ))

    def apply(self,did,args):
        """Propose an application; its resulting type still needs checking."""
        if type(args) is not list or not args:
            raise ValueError("closed arguments required")
        nodes=[]
        f=_append(nodes,self.expression(did))
        for a in args:
            _contract(self.profile,a)
        roots=[_append(nodes,a) for a in args]
        return _graph(nodes,_emit(nodes,"app",fn=f,args=roots))

    def synthesize(self,name,typ):
        """Try finite reviewed inhabitant templates for the supplied type.

        Every candidate is independently type checked. Unavailable backend
        defers search; rejected candidates do not show an empty type.
        """
        for term in inhabitants(typ,profile=self.profile):
            try:
                did=self.define(name,typ,term)
            except ReplayFailure as exc:
                state=exc.report.get("status")
                yield {"status":"deferred" if state in ("deferred","unavailable") else "rejected",
                       "diagnostic":exc.report}
                if state in ("deferred","unavailable"):
                    return
            else:
                yield {"status":"defined","id":did}
                return
        yield {"status":"unresolved"}


def inhabitants(typ,*,profile=INIT_PROFILE):
    """Generate constant, bound-variable and finite-index inhabitants.

    The type telescope is caller-supplied; this is not general type
    inference or a complete inhabitant enumeration.
    """
    _contract(profile,typ)
    binders=[]
    root=typ["root"]
    while typ["nodes"][root]["op"]=="forall":
        b=typ["nodes"][root]
        if b["binder"] in {x["binder"] for x in binders}:
            raise ValueError("synthesis requires distinct telescope binder IDs")
        binders.append(b)
        root=b["body"]

    def wrap(nodes,r):
        for b in reversed(binders):
            r=_emit(nodes,"lambda",binder=b["binder"],domain=b["domain"],body=r)
        return _graph(nodes,r)

    for b in reversed(binders):
        nodes=[dict(n) for n in typ["nodes"]]
        yield wrap(nodes,_emit(nodes,"var",binder=b["binder"]))
    for op in ("nat","Bool.true","Bool.false","True.intro"):
        nodes=[dict(n) for n in typ["nodes"]]
        r=_emit(nodes,"nat",value=0) if op=="nat" else _emit(nodes,"const",name=op)
        yield wrap(nodes,r)
    for b in binders:
        if typ["nodes"][b["domain"]]!={"op":"const","name":"Nat"}:
            continue
        nodes=[dict(n) for n in typ["nodes"]]
        x=_emit(nodes,"var",binder=b["binder"])
        z=_emit(nodes,"nat",value=0)
        fn=_emit(nodes,"const",name="Nat.zero_lt_succ")
        h=_emit(nodes,"app",fn=fn,args=[x])
        f=_emit(nodes,"const",name="Fin.mk")
        # The proof fixes the implicit Fin bound to Nat.succ x.
        yield wrap(nodes,_emit(nodes,"app",fn=f,args=[z,h]))


def contextual_equality(memory,equality,context,*,profile=INIT_PROFILE):
    """Lift a closed equality through a closed nondependent function."""
    item=memory.replay(equality)
    if item["record"]["profile"]!=profile:
        raise ValueError("cross-profile equality")
    g=item["record"]["graph"]
    r=g["nodes"][g["root"]]
    if r["op"]!="eq":
        raise ValueError("closed equality required")
    _contract(profile,context)
    nodes=[]
    f=_append(nodes,context)
    a,b=(_append(nodes,subgraph(g,r[k])) for k in ("left","right"))
    x=_emit(nodes,"app",fn=f,args=[a])
    y=_emit(nodes,"app",fn=f,args=[b])
    goal=_graph(nodes,_emit(nodes,"eq",left=x,right=y))
    return memory.admit(goal,{"kind":"congruence","context":context,"equality":equality},
                        profile=profile)


def equality_chain(memory,proofs,*,profile=INIT_PROFILE):
    """Compose an arbitrary finite iterable of adjacent checked equalities."""
    it=iter(proofs)
    try:
        rid=next(it)
    except StopIteration:
        raise ValueError("nonempty equality chain required") from None
    def sides(rid):
        item=memory.replay(rid)
        g=item["record"]["graph"]
        r=g["nodes"][g["root"]]
        if item["record"]["profile"]!=profile or r["op"]!="eq":
            raise ValueError("same-profile closed equality required")
        return [subgraph(g,r[k]) for k in ("left","right")]
    first,last=sides(rid)
    for other in it:
        _,end=sides(other)
        nodes=[]
        a,b=_append(nodes,first),_append(nodes,end)
        goal=_graph(nodes,_emit(nodes,"eq",left=a,right=b))
        # Eq.trans itself enforces definitional equality of the middle terms.
        rid=memory.admit(goal,{"kind":"transitivity","left":rid,"right":other},profile=profile)
        last=end
    return rid
