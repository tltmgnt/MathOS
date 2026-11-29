"""Rational mixed Tate filtration models and strict morphism checks.

The rational Hodge flag is complexified. Only pure (p,p) graded pieces
are supported; arbitrary mixed Hodge structures need complex period data.
"""
from mathos.research import rational_cohomology as rc
from mathos.research.derived_complexes import _rank,_join
from mathos.research.polynomial_forms import _same


def _identity(n):
    return rc.matrix(n,n,[[int(i==j) for j in range(n)] for i in range(n)])


def _coordinate(n,indices):
    return rc.matrix(n,len(indices),[[int(i==j) for j in indices] for i in range(n)])


def _inter(A,B):
    return _rank(A)+_rank(B)-_rank(_join(A,B))


def _flags(weights,hodge):
    if type(weights) is not list or len(weights)>32 or any(type(x) is not int or not 0<=x<=4 for x in weights):
        raise ValueError("Tate indices 0..4 and dimension <=32 required")
    n=len(weights)
    if type(hodge) is not list or len(hodge)!=4:
        raise ValueError("four matrices for F^1 through F^4 required")
    F=[_identity(n)]+list(map(rc._read,hodge))+[rc._zeros(n,0)]
    if any(A["rows"]!=n or _rank(A)!=A["cols"] for A in F):
        raise ValueError("Hodge flag matrices must be independent column bases")
    if any(_rank(_join(A,B))!=A["cols"] for A,B in zip(F,F[1:])):
        raise ValueError("Hodge filtration not decreasing")
    W=[_coordinate(n,[i for i,w in enumerate(weights) if w<=p]) for p in range(-1,5)]
    graded=[]
    for p in range(5):
        dim=W[p+1]["cols"]-W[p]["cols"]
        induced=[_inter(A,W[p+1])-_inter(A,W[p]) for A in F]
        if induced!=[dim if q<=p else 0 for q in range(6)]:
            raise ValueError("graded piece is not pure Tate type (p,p)")
        graded.append({"weight":2*p,"hodge_type":[p,p],"dimension":dim,
                       "induced_hodge_dimensions":induced})
    return W,F,graded


def structure(weights,hodge):
    W,F,G=_flags(weights,hodge)
    return {"schema":"rational-mixed-tate-filtrations/v1","tate_indices":weights[:],
            "weight_flags":list(map(rc._packed,W)),"hodge_flags":list(map(rc._packed,F)),
            "graded_pieces":G,"scope":"rational Hodge flags complexified, only Tate graded pieces"}


def verify_structure(weights,hodge,c):
    try:
        return _same(c,structure(weights,hodge))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def morphism(source_weights,source_hodge,target_weights,target_hodge,matrix):
    W,F,_=_flags(source_weights,source_hodge)
    V,G,_=_flags(target_weights,target_hodge)
    M=rc._read(matrix)
    if (M["rows"],M["cols"])!=(len(target_weights),len(source_weights)):
        raise ValueError("wrong morphism shape")
    def audit(A,B):
        out=[]
        for i,(a,b) in enumerate(zip(A,B)):
            I=rc._mul(M,a)
            r=_rank(I)
            if _rank(_join(b,I))!=_rank(b):
                raise ValueError("map does not preserve filtration")
            target_intersection=_inter(M,b)
            out.append({"index":i,"image_dimension":r,
                        "intersection_dimension":target_intersection,
                        "strict":r==target_intersection})
        return out
    w,f=audit(W,V),audit(F,G)
    return {"schema":"mixed-tate-filtered-morphism/v1",
            "source":structure(source_weights,source_hodge),
            "target":structure(target_weights,target_hodge),"map":rc._packed(M),
            "weight_checks":w,"hodge_checks":f,
            "strict":all(v["strict"] for v in w+f)}


def verify_morphism(source_weights,source_hodge,target_weights,target_hodge,matrix,c):
    try:
        return _same(c,morphism(source_weights,source_hodge,target_weights,target_hodge,matrix))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
