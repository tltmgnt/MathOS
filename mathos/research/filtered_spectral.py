"""Exact pages of a bounded decreasingly filtered rational complex.

Basis weights w define F^p as the span of basis vectors of weight >=p.
Compute Z_r and the quotient denominator by rational elimination, not
by assuming degeneration at E_1 or by comparing Euler characteristics.
"""
from mathos.research import rational_cohomology as rc
from mathos.research.derived_complexes import _validate,_join,_rank
from mathos.research.polynomial_forms import _same


def pages(dimensions,differentials,weights):
    D=_validate(dimensions,differentials)
    n=len(dimensions)
    if type(weights) is not list or len(weights)!=n or any(
        type(w) is not list or len(w)!=m or any(type(x) is not int or not 0<=x<=5 for x in w)
        for w,m in zip(weights,dimensions)):
        raise ValueError("one weight 0..5 per basis vector required")
    if sum(dimensions)>96:
        raise ValueError("total dimension cap exceeded")
    W=[[]]+weights+[[]]
    for i in range(n-1):
        if any(v and y<x for y,row in zip(weights[i+1],D[i+1]["entries"])
               for x,v in zip(weights[i],row)):
            raise ValueError("differential does not preserve filtration")

    def z(r,p,i):
        if not 0<=i<n:
            return rc._zeros(0,0)
        cols=[j for j,w in enumerate(weights[i]) if w>=p]
        bad=[row for w,row in zip(W[i+2],D[i+1]["entries"]) if w<p+r]
        A=rc.matrix(len(bad),len(cols),[[row[j] for j in cols] for row in bad])
        K=rc._kernel(*rc._reduce(A)[:2])
        ix={j:k for k,j in enumerate(cols)}
        return rc.matrix(dimensions[i],K["cols"],[
            K["entries"][ix[j]][:] if j in ix else [0]*K["cols"]
            for j in range(dimensions[i])])

    def quotient(r,p,i):
        Z=z(r,p,i)
        B=_join(z(r-1,p+1,i),rc._mul(D[i],z(r-1,p-r+1,i-1)))
        b=_rank(B)
        if _rank(_join(Z,B))!=Z["cols"]:
            raise ArithmeticError("spectral denominator not in numerator")
        return Z,B,Z["cols"]-b

    records=[]
    for r in range(1,8):
        dims=[]
        ranks=[]
        for i in range(n):
            ds=[]
            rs=[]
            for p in range(6):
                Z,B,h=quotient(r,p,i)
                ds.append(h)
                rank=0
                if i+1<n and p+r<=5:
                    TZ,TB,th=quotient(r,p+r,i+1)
                    image=rc._mul(D[i+1],Z)
                    if _rank(_join(TZ,image))!=TZ["cols"]:
                        raise ArithmeticError("page differential image outside target")
                    if _rank(_join(TB,rc._mul(D[i+1],B)))!=_rank(TB):
                        raise ArithmeticError("page differential does not descend")
                    rank=_rank(_join(TB,image))-_rank(TB)
                    if rank>min(h,th):
                        raise ArithmeticError("invalid page rank")
                rs.append(rank)
            dims.append(ds)
            ranks.append(rs)
        if records:
            prev=records[-1]
            q=r-1
            for i in range(n):
                for p in range(6):
                    incoming=prev["differential_ranks"][i-1][p-q] if i>0 and p>=q else 0
                    if dims[i][p]!=prev["dimensions"][i][p]-prev["differential_ranks"][i][p]-incoming:
                        raise ArithmeticError("page cohomology dimension mismatch")
        records.append({"page":r,"dimensions":dims,"differential_ranks":ranks})
    H=rc.cohomology(dimensions,differentials)
    if [sum(x) for x in records[-1]["dimensions"]]!=[x["betti"] for x in H["degrees"]]:
        raise ArithmeticError("associated graded limit mismatch")
    return {"schema":"finite-filtered-spectral-pages/v1","weights":weights,
            "complex":H,"pages":records,"stable_page":7,
            "scope":"bounded split filtration of rational cochain complexes; dimensions and differential ranks"}


def verify_pages(dimensions,differentials,weights,c):
    try:
        return _same(c,pages(dimensions,differentials,weights))
    except (ValueError,TypeError,KeyError,ArithmeticError,IndexError):
        return False
