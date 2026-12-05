"""Universal natural-number polynomial reasoning without model enumeration.

The coefficient normal form is exact and finite, while its interpretation
ranges over every natural-number assignment. A separate Lean/Mathlib replay
is required for theorem admission. Negative results use an explicit
separating assignment, not failed proof search.
"""
from remetheon.memory.theorem_memory import MATHLIB_PROFILE,_contract,_digest
from mathos.research import nat_conjectures as nat


def _add(a,b):
    c=a.copy()
    for m,v in b.items():
        c[m]=c.get(m,0)+v
    return c


def _mul(a,b):
    c={}
    for m,v in a.items():
        for n,w in b.items():
            k=tuple(x+y for x,y in zip(m,n))
            c[k]=c.get(k,0)+v*w
    return c


def _trace(u):
    u=nat._read(u)
    n=u["variables"]
    zero=(0,)*n
    out=[]
    for node in u["nodes"]:
        op=node["op"]
        if op=="var":
            p={tuple(int(i==node["index"]) for i in range(n)):1}
        elif op=="nat":
            p={zero:node["value"]} if node["value"] else {}
        elif op=="add":
            p=_add(out[node["left"]],out[node["right"]])
        else:
            p=_mul(out[node["left"]],out[node["right"]])
        out.append(p)
    return out


def _pack(p):
    # Hex encoding avoids the decimal string limit for coefficients.
    return [[list(m),format(c,"x")] for m,c in sorted(p.items())]


def _roots(u,left,right):
    if any(type(i) is not int or not 0<=i<len(u["nodes"]) for i in (left,right)):
        raise ValueError("invalid polynomial roots")


def _separate(a,b,n):
    # Specialize one coordinate at a time, preserving a nonzero signed
    # polynomial in the remaining variables. A nonzero coefficient
    # polynomial in the chosen coordinate has finitely many roots.
    # This avoids a Cartesian-product enumeration or enormous mandatory
    # Kronecker-encoded assignments.
    diff={m:a.get(m,0)-b.get(m,0) for m in a.keys()|b.keys()}
    diff={m:c for m,c in diff.items() if c}
    xs=[]
    for _ in range(n):
        x=0
        while True:
            reduced={}
            for m,c in diff.items():
                tail=m[1:]
                reduced[tail]=reduced.get(tail,0)+c*x**m[0]
            reduced={m:c for m,c in reduced.items() if c}
            if reduced:
                xs.append(x)
                diff=reduced
                break
            x+=1
    return xs


def certify(u,left,right):
    u=nat._read(u)
    _roots(u,left,right)
    t=_trace(u)
    a,b=t[left],t[right]
    witness=None
    if a!=b:
        xs=_separate(a,b,u["variables"])
        v=nat.values(u,xs)
        if v[left]==v[right]:
            raise ArithmeticError("separating substitution failed")
        witness={"assignment":[format(x,"x") for x in xs],
                 "left":format(v[left],"x"),"right":format(v[right],"x")}
    return {"version":"nat-polynomial/v1","universe":_digest(u),"left":left,"right":right,
            "trace":[_pack(p) for p in t],"status":"identity" if witness is None else "counterexample",
            "witness":witness}


def verify(u,left,right,certificate):
    """Replay every local normal form and independently evaluate a witness."""
    try:
        u=nat._read(u)
        _roots(u,left,right)
        if (type(certificate) is not dict or set(certificate)!=
                {"version","universe","left","right","trace","status","witness"}
                or certificate["version"]!="nat-polynomial/v1" or certificate["universe"]!=_digest(u)
                or certificate["left"]!=left or certificate["right"]!=right):
            return False
        t=_trace(u)
        if certificate["trace"]!=[_pack(p) for p in t]:
            return False
        if t[left]==t[right]:
            return certificate["status"]=="identity" and certificate["witness"] is None
        w=certificate["witness"]
        if (certificate["status"]!="counterexample" or type(w) is not dict
                or set(w)!={"assignment","left","right"}
                or type(w["assignment"]) is not list):
            return False
        xs=[int(s,16) for s in w["assignment"]]
        if any(x<0 for x in xs) or [format(x,"x") for x in xs]!=w["assignment"]:
            return False
        v=nat.values(u,xs)
        return v[left]!=v[right] and w["left"]==format(v[left],"x") and w["right"]==format(v[right],"x")
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def theorem(memory,u,left,right,certificate):
    """Admit an exact universal identity or a negated concrete instance."""
    if not verify(u,left,right,certificate):
        raise ValueError("invalid polynomial evidence")
    c=nat.law(u,["eq",left,right])
    if certificate["status"]=="identity":
        goal=nat.graph(u,c,profile=MATHLIB_PROFILE)
        strategy="ring"
    else:
        xs=[int(s,16) for s in certificate["witness"]["assignment"]]
        goal=nat.graph(u,c,assignment=xs,negate=True,profile=MATHLIB_PROFILE)
        strategy="decide"
    # Use class projections in Mathlib so algebraic tactics see the
    # reviewed semiring operations directly; the Nat binders fix the types.
    for node in goal["nodes"]:
        if node.get("op")=="const" and node["name"] in ("Nat.add","Nat.mul"):
            node["name"]={"Nat.add":"HAdd.hAdd","Nat.mul":"HMul.hMul"}[node["name"]]
    rid=memory.admit(goal,{"kind":"strategy","strategy":strategy},profile=MATHLIB_PROFILE)
    return {"proof":rid,"status":"universal_identity_checked" if strategy=="ring" else "counterinstance_checked",
            "goal":_contract(MATHLIB_PROFILE,goal)["id"]}
