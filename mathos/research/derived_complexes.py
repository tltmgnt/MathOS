"""Bounded finite rational cochain maps, mapping cones and tensor products.

These compute models in the derived category of Q-vector spaces, not
derived categories of arbitrary coherent sheaves.
"""
from mathos.research import rational_cohomology as rc
from mathos.research.polynomial_forms import _same


def _rank(A):
    return len(rc._reduce(A)[1])


def _zero(A):
    return not any(x for row in A["entries"] for x in row)


def _join(A,B):
    if A["rows"]!=B["rows"]:
        raise ValueError("incompatible column spaces")
    return rc.matrix(A["rows"],A["cols"]+B["cols"],
                     [a+b for a,b in zip(A["entries"],B["entries"])])


def _validate(ds,ds_maps):
    if type(ds) is not list or not 1<=len(ds)<=12 or any(type(n) is not int or not 0<=n<=64 for n in ds):
        raise ValueError("bounded cochain dimensions required")
    return rc._complex(ds,ds_maps)


def cone(source,source_d,target,target_d,maps):
    """Cone(f)^i = B^i plus A^(i+1), d=(d_B,f;0,-d_A).
    Both inputs use degrees 0..N-1; cone starts at -1.
    """
    A=_validate(source,source_d)
    B=_validate(target,target_d)
    n=len(source)
    if len(target)!=n or type(maps) is not list or len(maps)!=n:
        raise ValueError("same degree window and one map per degree required")
    F=list(map(rc._read,maps))
    for i,f in enumerate(F):
        if (f["rows"],f["cols"])!=(target[i],source[i]):
            raise ValueError("incorrect cochain map shape")
        if i+1<n and rc._mul(B[i+1],f)!=rc._mul(F[i+1],A[i+1]):
            raise ValueError("not a cochain map")
    ranks=[]
    for i,f in enumerate(F):
        K=rc._kernel(*rc._reduce(A[i+1])[:2])
        ranks.append(_rank(_join(B[i],rc._mul(f,K)))-_rank(B[i]))
    aa=source+[0]
    bb=[0]+target
    dims=[x+y for x,y in zip(bb,aa)]
    ds=[]
    for i in range(n):
        # i indexes cone degree i-1.
        top=B[i]
        bottom=A[i+1]
        ds.append(rc.matrix(dims[i+1],dims[i],
                   [r+s for r,s in zip(top["entries"],F[i]["entries"])]
                   +[[0]*bb[i]+[-x for x in row] for row in bottom["entries"]]))
    C=rc.cohomology(dims,ds)
    HA=rc.cohomology(source,source_d)
    HB=rc.cohomology(target,target_d)
    a=[x["betti"] for x in HA["degrees"]]+[0]
    b=[0]+[x["betti"] for x in HB["degrees"]]
    r=[0]+ranks+[0]
    expected=[b[i]-r[i]+a[i]-r[i+1] for i in range(n+1)]
    if expected!=[x["betti"] for x in C["degrees"]]:
        raise ArithmeticError("cone long exact sequence dimension mismatch")
    return {"schema":"finite-derived-cone/v1","source":HA,"target":HB,
            "cochain_maps":list(map(rc._packed,F)),"induced_ranks":ranks,
            "cone_first_degree":-1,"cone":C,"long_exact_dimensions":expected,
            "quasi_isomorphism":not any(expected)}


def verify_cone(source,source_d,target,target_d,maps,c):
    try:
        return _same(c,cone(source,source_d,target,target_d,maps))
    except (ValueError,TypeError,KeyError,ArithmeticError,IndexError):
        return False


def tensor(source,source_d,target,target_d):
    """Total complex of A tensor B, d(a tensor b)=da tensor b+(-1)^i a tensor db."""
    A=_validate(source,source_d)
    B=_validate(target,target_d)
    if sum(source)*sum(target)>256:
        raise ValueError("tensor total dimension cap exceeded")
    levels=[[] for _ in range(len(source)+len(target)-1)]
    for i,m in enumerate(source):
        for j,n in enumerate(target):
            levels[i+j].extend((i,j,a,b) for a in range(m) for b in range(n))
    ds=[]
    for k,(U,V) in enumerate(zip(levels,levels[1:])):
        idx={v:i for i,v in enumerate(V)}
        rows=[[0]*len(U) for _ in V]
        for c,(i,j,a,b) in enumerate(U):
            for u,row in enumerate(A[i+1]["entries"]):
                rows[idx[i+1,j,u,b]][c]+=row[a]
            for v,row in enumerate(B[j+1]["entries"]):
                rows[idx[i,j+1,a,v]][c]+=(-1)**i*row[b]
        ds.append(rc.matrix(len(V),len(U),rows))
    C=rc.cohomology(list(map(len,levels)),ds)
    a=[x["betti"] for x in rc.cohomology(source,source_d)["degrees"]]
    b=[x["betti"] for x in rc.cohomology(target,target_d)["degrees"]]
    expected=[0]*len(levels)
    for i,x in enumerate(a):
        for j,y in enumerate(b):
            expected[i+j]+=x*y
    if expected!=[x["betti"] for x in C["degrees"]]:
        raise ArithmeticError("Kunneth dimension mismatch")
    return {"schema":"finite-derived-tensor/v1","total":C,"kunneth_dimensions":expected}


def verify_tensor(source,source_d,target,target_d,c):
    try:
        return _same(c,tensor(source,source_d,target,target_d))
    except (ValueError,TypeError,KeyError,ArithmeticError,IndexError):
        return False
