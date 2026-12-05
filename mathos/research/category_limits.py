"""Finite diagram cones, limits and colimits with universal-property replay."""
from itertools import product
from remetheon.memory.theorem_memory import _digest
from mathos.research.finite_categories import checked,_verify_functor,_idx,_hom


def _inputs(j,c,d):
    j,c=checked(j),checked(c)
    if not _verify_functor(j,c,d):
        raise ValueError("invalid diagram functor")
    return j,c


def _cone(j,c,d,apex,legs,dual):
    _idx(apex,c["objects"])
    if type(legs) is not list or len(legs)!=j["objects"]:
        raise ValueError("one leg per diagram object required")
    legs=[_idx(a,len(c["arrows"])) for a in legs]
    for x,a in enumerate(legs):
        v=d["objects"][x]
        if c["arrows"][a]!=([v,apex] if dual else [apex,v]):
            raise ValueError("cone endpoint mismatch")
    m=c["comp"]
    for f,(s,t) in enumerate(j["arrows"]):
        a=d["arrows"][f]
        if (m[legs[t]][a]!=legs[s] if dual else m[a][legs[s]]!=legs[t]):
            raise ValueError("cone square does not commute")
    return {"apex":apex,"legs":legs}


def _cones(j,c,d,dual):
    for x in range(c["objects"]):
        pools=[_hom(c,y,x) if dual else _hom(c,x,y) for y in d["objects"]]
        for legs in product(*pools):
            try:
                yield _cone(j,c,d,x,list(legs),dual)
            except ValueError:
                continue


def cones(j,c,d,*,dual=False):
    j,c=_inputs(j,c,d)
    if type(dual) is not bool:
        raise ValueError("invalid dual flag")
    yield from _cones(j,c,d,dual)


def _mediators(c,chosen,other,dual):
    a,b=chosen["apex"],other["apex"]
    m=c["comp"]
    for h in (_hom(c,a,b) if dual else _hom(c,b,a)):
        if all((m[h][x] if dual else m[x][h])==y
               for x,y in zip(chosen["legs"],other["legs"])):
            yield h


def _universal(j,c,d,apex,legs,dual):
    chosen=_cone(j,c,d,apex,legs,dual)
    witnesses=[]
    for other in _cones(j,c,d,dual):
        found=list(_mediators(c,chosen,other,dual))
        if len(found)!=1:
            return {"version":"finite-universal/v1","diagram":_digest(d),"dual":dual,
                    "cone":chosen,"status":"not_universal",
                    "failure":{"cone":other,"mediators":found},"witnesses":witnesses}
        witnesses.append({"cone":other,"mediator":found[0]})
    return {"version":"finite-universal/v1","diagram":_digest(d),"dual":dual,
            "cone":chosen,"status":"colimit" if dual else "limit",
            "failure":None,"witnesses":witnesses}


def universal(j,c,d,apex,legs,*,dual=False):
    """Test one cone or cocone against all cones or cocones in the ambient category."""
    j,c=_inputs(j,c,d)
    if type(dual) is not bool:
        raise ValueError("invalid dual flag")
    return _universal(j,c,d,apex,legs,dual)


def verify_universal(j,c,d,certificate):
    try:
        cone=certificate["cone"]
        return certificate==universal(j,c,d,cone["apex"],cone["legs"],dual=certificate["dual"])
    except (ValueError,TypeError,KeyError,IndexError):
        return False


def discover_limits(j,c,d,*,dual=False):
    """Enumerate universal cones lazily; absence only follows after exhaustion."""
    j,c=_inputs(j,c,d)
    if type(dual) is not bool:
        raise ValueError("invalid dual flag")
    for x in _cones(j,c,d,dual):
        r=_universal(j,c,d,x["apex"],x["legs"],dual)
        if r["status"]!="not_universal":
            yield r
