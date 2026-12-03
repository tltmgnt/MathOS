"""Typed universal equations and explicit finite-theory transport.

Only equations over the reviewed signature are supported. Transport is
an exact finite-model result, not a formal Lean theorem or an inference
from two structures sharing a name.
"""
from itertools import product
from remetheon.memory.theorem_memory import _digest
from mathos.research.finite_algebra import SIGNATURES, SORTS, checked, _op
from mathos.research.algebra_morphisms import verify_morphism


def equation(kind,variables,nodes,left,right):
    if type(kind) is not str or kind not in SIGNATURES:
        raise ValueError("unknown signature")
    if type(variables) is not list or any(s not in SORTS[kind] for s in variables):
        raise ValueError("invalid variable sorts")
    if type(nodes) is not list or not nodes:
        raise ValueError("nonempty term DAG required")
    sorts=[]
    clean=[]
    for i,b in enumerate(nodes):
        if type(b) is not dict:
            raise ValueError("invalid term")
        if b.get("op")=="var" and set(b)=={"op","index"}:
            j=b["index"]
            if type(j) is not int or not 0<=j<len(variables):
                raise ValueError("invalid variable")
            s=variables[j]
        else:
            if set(b)!={"op","args"} or type(b["op"]) is not str or b["op"] not in SIGNATURES[kind]:
                raise ValueError("unknown operation")
            args=b["args"]
            ins,s=SIGNATURES[kind][b["op"]]
            if (type(args) is not list or any(type(j) is not int or not 0<=j<i for j in args)
                    or tuple(sorts[j] for j in args)!=ins):
                raise ValueError("invalid typed arguments")
        sorts.append(s)
        clean.append({"op":b["op"],"index":b["index"]} if b["op"]=="var"
                     else {"op":b["op"],"args":b["args"][:]})
    if (any(type(i) is not int or not 0<=i<len(nodes) for i in (left,right))
            or sorts[left]!=sorts[right]):
        raise ValueError("equation needs two terms of the same sort")
    return {"kind":kind,"variables":variables[:],"nodes":clean,"left":left,"right":right}


def _read(e):
    if type(e) is not dict or set(e)!={"kind","variables","nodes","left","right"}:
        raise ValueError("invalid equation")
    return equation(e["kind"],e["variables"],e["nodes"],e["left"],e["right"])


def _evaluate(a,e,xs):
    values=[]
    for b in e["nodes"]:
        values.append(xs[b["index"]] if b["op"]=="var" else
                      _op(a,b["op"],*(values[j] for j in b["args"])))
    return values[e["left"]],values[e["right"]]


def certify_equation(a,e):
    a=checked(a)
    e=_read(e)
    if a["kind"]!=e["kind"]:
        raise ValueError("equation signature differs from structure")
    count=0
    witness=None
    for xs in product(*(range(a["sizes"][s]) for s in e["variables"])):
        count+=1
        l,r=_evaluate(a,e,xs)
        if l!=r:
            witness={"assignment":list(xs),"left":l,"right":r}
            break
    return {"version":"finite-equation/v1","structure":_digest(a),"equation":_digest(e),
            "status":"holds" if witness is None else "counterexample",
            "assignments_checked":count,"witness":witness}


def verify_equation(a,e,c):
    try:
        return c==certify_equation(a,e)
    except (ValueError,TypeError,KeyError,IndexError):
        return False


def transport(a,b,e,source,iso):
    """Carry a true equation or a counterexample through a checked isomorphism.

    Equational evaluation commutes with the operation-preserving map
    by induction on the DAG, and bijectivity covers every assignment.
    The receiving verifier also checks the concrete target witness.
    """
    a,b=checked(a),checked(b)
    e=_read(e)
    if (not verify_equation(a,e,source) or not verify_morphism(a,b,iso)
            or iso["status"]!="isomorphism"):
        raise ValueError("checked source equation and isomorphism required")
    witness=None
    if source["status"]=="counterexample":
        xs=[iso["map"][s][x] for s,x in zip(e["variables"],source["witness"]["assignment"])]
        l,r=_evaluate(b,e,xs)
        if l==r:
            raise ArithmeticError("transported counterexample collapsed")
        witness={"assignment":xs,"left":l,"right":r}
    return {"version":"finite-equation-transport/v1","source":_digest(a),
            "target":_digest(b),"equation":_digest(e),"source_evidence":source,
            "isomorphism":iso,"status":source["status"],"witness":witness}


def verify_transport(a,b,e,c):
    try:
        return c==transport(a,b,e,c["source_evidence"],c["isomorphism"])
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
