"""Data-only natural-number law language, exact sampling and UMIR translation.

Sampling is a discovery heuristic, never universal validity. Every
candidate is a universally quantified Nat proposition with optional
conjunctive premises. The very same translator builds closed instances.
"""
from itertools import product
from remetheon.memory.theorem_memory import _contract, INIT_PROFILE


def _nat(x):
    return type(x) is int and x>=0


def universe(variables,nodes):
    if not _nat(variables) or type(nodes) is not list or not nodes:
        raise ValueError("invalid natural-number term universe")
    out=[]
    for i,n in enumerate(nodes):
        if type(n) is not dict:
            raise ValueError("invalid term")
        op=n.get("op")
        if op=="var" and set(n)=={"op","index"} and _nat(n["index"]) and n["index"]<variables:
            pass
        elif op=="nat" and set(n)=={"op","value"} and _nat(n["value"]):
            pass
        elif (op in ("add","mul") and set(n)=={"op","left","right"}
              and all(_nat(n[k]) and n[k]<i for k in ("left","right"))):
            pass
        else:
            raise ValueError("invalid term or forward reference")
        out.append(dict(n))
    return {"variables":variables,"nodes":out}


def _read(u):
    if type(u) is not dict or set(u)!={"variables","nodes"}:
        raise ValueError("invalid universe")
    return universe(u["variables"],u["nodes"])


def _relation(u,r):
    if (type(r) is not list or len(r)!=3 or r[0] not in ("eq","le")
            or any(not _nat(x) or x>=len(u["nodes"]) for x in r[1:])):
        raise ValueError("invalid relation")
    op,a,b=r
    if op=="eq" and a>b:
        a,b=b,a
    return [op,a,b]


def law(u,conclusion,premises=None):
    u=_read(u)
    conclusion=_relation(u,conclusion)
    premises=[] if premises is None else premises
    if type(premises) is not list:
        raise ValueError("invalid premises")
    guards=sorted(set(tuple(_relation(u,r)) for r in premises))
    if tuple(conclusion) in guards:
        raise ValueError("conclusion cannot be its own premise")
    return {"conclusion":conclusion,"premises":[list(r) for r in guards]}


def _law(u,c):
    if type(c) is not dict or set(c)!={"conclusion","premises"}:
        raise ValueError("invalid law")
    if law(u,c["conclusion"],c["premises"])!=c:
        raise ValueError("noncanonical law")
    return c


def _assignment(u,a):
    if type(a) is not list or len(a)!=u["variables"] or any(not _nat(x) for x in a):
        raise ValueError("invalid natural-number assignment")
    return a


def values(u,a):
    u=_read(u)
    a=_assignment(u,a)
    result=[]
    for n in u["nodes"]:
        op=n["op"]
        if op=="var":
            x=a[n["index"]]
        elif op=="nat":
            x=n["value"]
        elif op=="add":
            x=result[n["left"]]+result[n["right"]]
        else:
            x=result[n["left"]]*result[n["right"]]
        result.append(x)
    return result


def holds(r,v):
    op,a,b=r
    return v[a]==v[b] if op=="eq" else v[a]<=v[b]


def observe(u,c,a):
    u=_read(u)
    c=_law(u,c)
    v=values(u,a)
    return {"applicable":all(holds(r,v) for r in c["premises"]),
            "conclusion":holds(c["conclusion"],v)}


def graph(u,c,*,assignment=None,negate=False,profile=INIT_PROFILE):
    """Build exact universal law or closed instance; optionally negate it."""
    u=_read(u)
    c=_law(u,c)
    if assignment is not None:
        _assignment(u,assignment)
    nodes=[]
    def emit(op,**kw):
        nodes.append({"op":op,**kw})
        return len(nodes)-1
    nat=emit("const",name="Nat")
    constants={op:emit("const",name=name) for op,name in
               (("add","Nat.add"),("mul","Nat.mul"),("le","LE.le"))}
    vars_=[emit("var",binder=i) if assignment is None else emit("nat",value=assignment[i])
           for i in range(u["variables"])]
    terms=[]
    for n in u["nodes"]:
        op=n["op"]
        if op=="var":
            i=vars_[n["index"]]
        elif op=="nat":
            i=emit("nat",value=n["value"])
        else:
            i=emit("app",fn=constants[op],args=[terms[n["left"]],terms[n["right"]]])
        terms.append(i)
    def rel(r):
        op,a,b=r
        return (emit("eq",left=terms[a],right=terms[b]) if op=="eq"
                else emit("app",fn=constants["le"],args=[terms[a],terms[b]]))
    root=rel(c["conclusion"])
    for premise in reversed(c["premises"]):
        root=emit("arrow",left=rel(premise),right=root)
    if assignment is None:
        for i in reversed(range(u["variables"])):
            root=emit("forall",binder=i,domain=nat,body=root)
    if negate:
        root=emit("not",arg=root)
    g={"nodes":nodes,"root":root}
    _contract(profile,g)
    return g


def relations(u):
    """Stream all distinct-term equality and order hypotheses."""
    n=len(_read(u)["nodes"])
    for j in range(1,n):
        for i in range(j):
            yield ["eq",i,j]
            yield ["le",i,j]
            yield ["le",j,i]


def assignments(variables):
    """Fair enumeration of Nat^variables by maximum-coordinate shells."""
    if not _nat(variables):
        raise ValueError("invalid variable count")
    if variables==0:
        yield []
        return
    shell=0
    while True:
        for a in product(range(shell+1),repeat=variables):
            if max(a)==shell:
                yield list(a)
        shell+=1


def proposals(u,samples):
    """Enumerate observed laws with at least one positive example.

    False samples are not discarded; the lab uses them for CEGIS.
    """
    u=_read(u)
    observed=[values(u,a) for a in samples]
    for r in relations(u):
        if any(holds(r,v) for v in observed):
            yield law(u,r)


def refinements(u,c,samples):
    """Add a premise excluding all known failures and retaining a positive example.

    Existing premises stay intact. No claim of weakest or sufficient
    hypotheses follows from finite observations.
    """
    u=_read(u)
    c=_law(u,c)
    good,bad=[],[]
    for a in samples:
        v=values(u,a)
        if all(holds(r,v) for r in c["premises"]):
            (good if holds(c["conclusion"],v) else bad).append(v)
    if not good or not bad:
        return
    for r in relations(u):
        if r==c["conclusion"] or r in c["premises"]:
            continue
        # Avoid an identical order premise under equality's orientation,
        # and require actual discrimination of the observed failures.
        if all(not holds(r,v) for v in bad) and any(holds(r,v) for v in good):
            yield law(u,c["conclusion"],[*c["premises"],r])
