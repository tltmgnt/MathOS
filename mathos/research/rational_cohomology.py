"""Exact finite-dimensional rational cochain and harmonic-space certificates.

The finite-dimensional Euclidean Hodge decomposition here is linear algebra,
not the (p,q) decomposition of a smooth projective complex variety.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational, pack


def matrix(rows, cols, entries):
    """Explicit shape preserves maps from/to zero-dimensional spaces."""
    if (type(rows) is not int or rows<0 or type(cols) is not int or cols<0
            or type(entries) is not list or len(entries)!=rows
            or any(type(r) is not list or len(r)!=cols for r in entries)):
        raise ValueError("invalid matrix dimensions")
    return {"rows":rows,"cols":cols,"entries":[[rational(x) for x in r] for r in entries]}


def _read(a):
    if type(a) is not dict or set(a)!={"rows","cols","entries"}:
        raise ValueError("invalid matrix record")
    return matrix(a["rows"],a["cols"],a["entries"])


def _zeros(m,n):
    return matrix(m,n,[[0]*n for _ in range(m)])


def _transpose(a):
    return matrix(a["cols"],a["rows"],
                  [[a["entries"][i][j] for i in range(a["rows"])] for j in range(a["cols"])])


def _mul(a,b):
    if a["cols"]!=b["rows"]:
        raise ValueError("incompatible matrix product")
    return matrix(a["rows"],b["cols"],[
        [sum((a["entries"][i][k]*b["entries"][k][j] for k in range(a["cols"])),Fraction(0))
         for j in range(b["cols"])] for i in range(a["rows"])])


def _add(a,b):
    if (a["rows"],a["cols"])!=(b["rows"],b["cols"]):
        raise ValueError("incompatible matrix sum")
    return matrix(a["rows"],a["cols"],
                  [[x+y for x,y in zip(r,s)] for r,s in zip(a["entries"],b["entries"])])


def _packed(a):
    return {"rows":a["rows"],"cols":a["cols"],
            "entries":[[pack(x) for x in row] for row in a["entries"]]}


def _reduce(a):
    """RREF with an invertible row-operation transcript."""
    r=[row[:] for row in a["entries"]]
    pivots,ops=[],[]
    m,n=a["rows"],a["cols"]
    i=0
    for j in range(n):
        p=next((k for k in range(i,m) if r[k][j]),None)
        if p is None:
            continue
        if p!=i:
            r[p],r[i]=r[i],r[p]
            ops.append(["swap",i,p])
        factor=1/r[i][j]
        if factor!=1:
            r[i]=[x*factor for x in r[i]]
            ops.append(["scale",i,pack(factor)])
        for k in range(m):
            if k!=i and r[k][j]:
                factor=-r[k][j]
                r[k]=[x+factor*y for x,y in zip(r[k],r[i])]
                ops.append(["add",k,i,pack(factor)])
        pivots.append(j)
        i+=1
        if i==m:
            break
    return matrix(m,n,r),pivots,ops


def rank_certificate(a):
    a=_read(a)
    r,pivots,ops=_reduce(a)
    return {"rref":_packed(r),"pivots":pivots,"operations":ops}


def _replay(a,cert):
    from mathos.research.analytic_intervals import unpack
    if type(cert) is not dict or set(cert)!={"rref","pivots","operations"}:
        raise ValueError("invalid row certificate")
    m,n=a["rows"],a["cols"]
    r=[row[:] for row in a["entries"]]
    def idx(i):
        if type(i) is not int or not 0<=i<m:
            raise ValueError("row index outside matrix")
        return i
    if type(cert["operations"]) is not list:
        raise ValueError("invalid transcript")
    for op in cert["operations"]:
        if type(op) is not list or not op:
            raise ValueError("invalid row operation")
        if op[0]=="swap" and len(op)==3:
            i,j=idx(op[1]),idx(op[2])
            r[i],r[j]=r[j],r[i]
        elif op[0]=="scale" and len(op)==3:
            i,q=idx(op[1]),unpack(op[2])
            if not q:
                raise ValueError("singular scale")
            r[i]=[q*x for x in r[i]]
        elif op[0]=="add" and len(op)==4:
            i,j,q=idx(op[1]),idx(op[2]),unpack(op[3])
            if i==j:
                raise ValueError("row addition must have distinct indices")
            r[i]=[x+q*y for x,y in zip(r[i],r[j])]
        else:
            raise ValueError("invalid operation")
    pivots=[]
    zero_seen=False
    for i,row in enumerate(r):
        p=next((j for j,x in enumerate(row) if x),None)
        if p is None:
            zero_seen=True
            continue
        if (zero_seen or (pivots and p<=pivots[-1]) or row[p]!=1
                or any(r[k][p] for k in range(m) if k!=i)):
            raise ValueError("not reduced echelon form")
        pivots.append(p)
    out=matrix(m,n,r)
    if cert["pivots"]!=pivots or cert["rref"]!=_packed(out):
        raise ValueError("row evidence mismatch")
    return out,pivots


def verify_rank(a,cert):
    try:
        _replay(_read(a),cert)
        return True
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError):
        return False


def _kernel(r,pivots):
    """Canonical nullspace basis as a matrix of column vectors."""
    n=r["cols"]
    used=set(pivots)
    free=[j for j in range(n) if j not in used]
    v=[[Fraction(int(i==j)) for j in free] for i in range(n)]
    for i,p in enumerate(pivots):
        v[p]=[-r["entries"][i][j] for j in free]
    return matrix(n,len(free),v)


def _complex(dimensions,differentials):
    if (type(dimensions) is not list or not dimensions
            or any(type(n) is not int or n<0 for n in dimensions)
            or type(differentials) is not list or len(differentials)!=len(dimensions)-1):
        raise ValueError("invalid finite cochain complex")
    d=[_read(a) for a in differentials]
    for i,a in enumerate(d):
        if (a["rows"],a["cols"])!=(dimensions[i+1],dimensions[i]):
            raise ValueError("wrong differential shape")
    if any(any(x for row in _mul(b,a)["entries"] for x in row) for a,b in zip(d,d[1:])):
        raise ValueError("d squared must vanish")
    return [_zeros(dimensions[0],0),*d,_zeros(0,dimensions[-1])]


def _laplacian(incoming,outgoing):
    return _add(_mul(incoming,_transpose(incoming)),_mul(_transpose(outgoing),outgoing))


def _degree(n,a,b,ra,rb,rl):
    rank_a,rank_b=len(ra[1]),len(rb[1])
    betti=n-rank_a-rank_b
    harmonic=_kernel(*rl)
    if harmonic["cols"]!=betti:
        raise ArithmeticError("harmonic dimension mismatch")
    if (any(x for row in _mul(b,harmonic)["entries"] for x in row)
            or any(x for row in _mul(_transpose(a),harmonic)["entries"] for x in row)):
        raise ArithmeticError("harmonic representative mismatch")
    return {"betti":betti,"cycles":n-rank_b,"boundaries":rank_a,
            "harmonic_basis":_packed(harmonic)}


def cohomology(dimensions,differentials):
    """Produce ranks and canonical harmonic representatives of H^k over Q."""
    d=_complex(dimensions,differentials)
    ranks=[rank_certificate(a) for a in d]
    checked=[_replay(a,c) for a,c in zip(d,ranks)]
    laps,degrees=[],[]
    for i,n in enumerate(dimensions):
        a,b=d[i:i+2]
        lap=_laplacian(a,b)
        cert=rank_certificate(lap)
        laps.append(cert)
        degrees.append(_degree(n,a,b,checked[i],checked[i+1],_replay(lap,cert)))
    return {"version":"rational-cochain/v1","dimensions":dimensions[:],
            "differentials":[_packed(a) for a in d[1:-1]],
            "ranks":ranks,"laplacians":laps,"degrees":degrees,
            "euler":sum((-1)**i*n for i,n in enumerate(dimensions))}


def verify_cohomology(dimensions,differentials,cert):
    try:
        d=_complex(dimensions,differentials)
        if (set(cert)!={"version","dimensions","differentials","ranks","laplacians","degrees","euler"}
                or cert["version"]!="rational-cochain/v1" or cert["dimensions"]!=dimensions
                or cert["differentials"]!=[_packed(a) for a in d[1:-1]]
                or len(cert["ranks"])!=len(d) or len(cert["laplacians"])!=len(dimensions)
                or len(cert["degrees"])!=len(dimensions)):
            return False
        ranks=[_replay(a,c) for a,c in zip(d,cert["ranks"])]
        degrees=[]
        for i,n in enumerate(dimensions):
            a,b=d[i:i+2]
            lap=_replay(_laplacian(a,b),cert["laplacians"][i])
            degrees.append(_degree(n,a,b,ranks[i],ranks[i+1],lap))
        euler=sum((-1)**i*n for i,n in enumerate(dimensions))
        return (cert["degrees"]==degrees and cert["euler"]==euler
                and euler==sum((-1)**i*r["betti"] for i,r in enumerate(degrees)))
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,ArithmeticError):
        return False


def simplicial_cochains(facets):
    """Generate all faces of a finite abstract simplicial complex.

    Vertices are nonnegative integers; ascending vertex order fixes
    orientations. Returns dimensions and coboundary matrices over Q.
    """
    from itertools import combinations
    if type(facets) is not list:
        raise ValueError("expected facets")
    levels={}
    for facet in facets:
        if (type(facet) is not list or not facet or
                any(type(v) is not int or v<0 for v in facet) or len(set(facet))!=len(facet)):
            raise ValueError("invalid simplex")
        f=sorted(facet)
        for k in range(1,len(f)+1):
            levels.setdefault(k,set()).update(combinations(f,k))
    faces=[sorted(levels[k]) for k in range(1,max(levels,default=0)+1)] or [[]]
    matrices=[]
    for a,b in zip(faces,faces[1:]):
        index={f:i for i,f in enumerate(a)}
        rows=[]
        for face in b:
            row=[0]*len(a)
            for j in range(len(face)):
                row[index[face[:j]+face[j+1:]]]=(-1)**j
            rows.append(row)
        matrices.append(matrix(len(b),len(a),rows))
    return [len(f) for f in faces],matrices
