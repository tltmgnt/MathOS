"""Oriented simplicial pullback, rational cohomology transport and homotopy.

All complexes are finite abstract simplicial complexes. Degenerate images
map to zero in the oriented simplicial chain complex. The existing rational
cochain rank/harmonic certificates provide the quotient bases. No claim of
general singular/de Rham comparison or homotopy decision is made.
"""
import json
from itertools import combinations
from mathos.research import rational_cohomology as rc
from mathos.research.analytic_intervals import unpack


def _same(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def _faces(facets):
    dimensions, _ = rc.simplicial_cochains(facets)
    faces=[sorted({s for f in facets for s in combinations(sorted(f),k+1)})
           for k in range(len(dimensions))]
    if list(map(len,faces)) != dimensions:
        raise ArithmeticError("face enumeration mismatch")
    return faces


def _data(source,target):
    x,y=_faces(source),_faces(target)
    n=max(len(x),len(y))
    x=x+[[] for _ in range(n-len(x))]
    y=y+[[] for _ in range(n-len(y))]
    def coboundaries(levels):
        out=[]
        for a,b in zip(levels,levels[1:]):
            index={s:i for i,s in enumerate(a)}
            rows=[]
            for s in b:
                row=[0]*len(a)
                for j in range(len(s)):
                    row[index[s[:j]+s[j+1:]]]=(-1)**j
                rows.append(row)
            out.append(rc.matrix(len(b),len(a),rows))
        return out+[rc._zeros(0,len(levels[-1]))]
    return x,y,coboundaries(x),coboundaries(y)


def _vertex_map(x,y,images):
    if type(images) is not list or len(images)!=len(x[0]):
        raise ValueError("supply one image per ascending source vertex")
    vertices={s[0] for s in y[0]}
    if any(type(v) is not int or v not in vertices for v in images):
        raise ValueError("invalid target vertex")
    f=dict(zip((s[0] for s in x[0]),images))
    allowed=set(s for level in y for s in level)
    if any(tuple(sorted({f[v] for v in s})) not in allowed for level in x for s in level):
        raise ValueError("map does not preserve simplices")
    return f


def _oriented(vertices):
    if len(set(vertices))!=len(vertices):
        return None,0
    sign=(-1)**sum(a>b for i,a in enumerate(vertices) for b in vertices[i+1:])
    return tuple(sorted(vertices)),sign


def _pullbacks(x,y,f):
    out=[]
    for a,b in zip(x,y):
        index={s:i for i,s in enumerate(b)}
        rows=[]
        for s in a:
            row=[0]*len(b)
            face,sign=_oriented([f[v] for v in s])
            if sign:
                row[index[face]]=sign
            rows.append(row)
        out.append(rc.matrix(len(a),len(b),rows))
    return out


def _check_chain(dx,dy,p):
    for k in range(len(p)-1):
        if rc._mul(dx[k],p[k])!=rc._mul(p[k+1],dy[k]):
            raise ArithmeticError("coboundary square does not commute")


def _unpack_matrix(a):
    return rc.matrix(a["rows"],a["cols"],[[unpack(q) for q in row] for row in a["entries"]])


def _join(a,b):
    if a["rows"]!=b["rows"]:
        raise ValueError("row mismatch")
    return rc.matrix(a["rows"],a["cols"]+b["cols"],
                     [r+s for r,s in zip(a["entries"],b["entries"])])


def _solve(a,b):
    """Exact solution to Ax=b, with free variables zero; reject inconsistency."""
    augmented=_join(a,b)
    r,pivots,_=rc._reduce(augmented)
    if any(j>=a["cols"] for j in pivots):
        raise ArithmeticError("cocycle quotient decomposition failed")
    entries=[[0]*b["cols"] for _ in range(a["cols"])]
    for i,j in enumerate(pivots):
        entries[j]=r["entries"][i][a["cols"]:]
    result=rc.matrix(a["cols"],b["cols"],entries)
    if rc._mul(a,result)!=b:
        raise ArithmeticError("linear witness does not replay")
    return result


def transport(source,target,images):
    """Certificate for f*: H^k(target;Q) -> H^k(source;Q) in harmonic bases.

    For every target harmonic basis vector the certificate gives source
    harmonic coordinates and an explicit coboundary primitive.
    """
    x,y,dx,dy=_data(source,target)
    f=_vertex_map(x,y,images)
    p=_pullbacks(x,y,f)
    _check_chain(dx,dy,p)
    cx=rc.cohomology(list(map(len,x)),dx[:-1])
    cy=rc.cohomology(list(map(len,y)),dy[:-1])
    degrees=[]
    for k,F in enumerate(p):
        hx=_unpack_matrix(cx["degrees"][k]["harmonic_basis"])
        hy=_unpack_matrix(cy["degrees"][k]["harmonic_basis"])
        d=dx[k-1] if k else rc._zeros(len(x[k]),0)
        pulled=rc._mul(F,hy)
        coeff=_solve(_join(d,hx),pulled)
        q=d["cols"]
        primitive=rc.matrix(q,hy["cols"],coeff["entries"][:q])
        induced=rc.matrix(hx["cols"],hy["cols"],coeff["entries"][q:])
        if rc._add(rc._mul(d,primitive),rc._mul(hx,induced))!=pulled:
            raise ArithmeticError("invalid quotient witness")
        degrees.append({"degree":k,"pullback":rc._packed(F),
                        "induced":rc._packed(induced),"primitive":rc._packed(primitive)})
    return {"schema":"simplicial-cohomology-transport/v1",
            "source_faces":[[list(s) for s in a] for a in x],
            "target_faces":[[list(s) for s in a] for a in y],
            "images":images[:],"source_cohomology":cx,"target_cohomology":cy,
            "degrees":degrees}


def verify_transport(source,target,images,c):
    """Rebuild oriented maps and replay rank and quotient witnesses."""
    try:
        x,y,dx,dy=_data(source,target)
        f=_vertex_map(x,y,images)
        p=_pullbacks(x,y,f)
        _check_chain(dx,dy,p)
        if (type(c) is not dict or set(c)!={"schema","source_faces","target_faces","images",
                "source_cohomology","target_cohomology","degrees"}
                or c["schema"]!="simplicial-cohomology-transport/v1"
                or not _same(c["images"],images)
                or not _same(c["source_faces"],[[list(s) for s in a] for a in x])
                or not _same(c["target_faces"],[[list(s) for s in a] for a in y])
                or type(c["degrees"]) is not list or len(c["degrees"])!=len(p)):
            return False
        cx,cy=c["source_cohomology"],c["target_cohomology"]
        if not (rc.verify_cohomology(list(map(len,x)),dx[:-1],cx)
                and rc.verify_cohomology(list(map(len,y)),dy[:-1],cy)):
            return False
        # Existing rank verifier uses Python numeric equality in parts;
        # enforce canonical JSON for its deterministic invariant fields.
        for k,F in enumerate(p):
            w=c["degrees"][k]
            if (type(w) is not dict or set(w)!={"degree","pullback","induced","primitive"}
                    or type(w["degree"]) is not int or w["degree"]!=k
                    or not _same(w["pullback"],rc._packed(F))):
                return False
            hx=_unpack_matrix(cx["degrees"][k]["harmonic_basis"])
            hy=_unpack_matrix(cy["degrees"][k]["harmonic_basis"])
            d=dx[k-1] if k else rc._zeros(len(x[k]),0)
            H,Q=_unpack_matrix(w["induced"]),_unpack_matrix(w["primitive"])
            if (H["rows"],H["cols"],Q["rows"],Q["cols"])!=(hx["cols"],hy["cols"],d["cols"],hy["cols"]):
                return False
            if not _same(w["induced"],rc._packed(H)) or not _same(w["primitive"],rc._packed(Q)):
                return False
            if rc._add(rc._mul(d,Q),rc._mul(hx,H))!=rc._mul(F,hy):
                return False
        # Reject altered invariant metadata even if Python equates bool and int.
        for cert,dims,ds in ((cx,list(map(len,x)),dx[:-1]),(cy,list(map(len,y)),dy[:-1])):
            expected=rc.cohomology(dims,ds)
            if not all(_same(cert[key],expected[key]) for key in ("dimensions","degrees","euler","differentials")):
                return False
        return True
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError):
        return False


def contiguity(source,target,first,second):
    """Check simplicial contiguity and construct the signed prism homotopy.

    If f(s) union g(s) is a simplex for every s, the linear interpolations
    of their geometric realizations stay in that simplex. The algebraic
    prism also explicitly verifies g* - f* = d P + P d on cochains.
    """
    x,y,dx,dy=_data(source,target)
    f,g=_vertex_map(x,y,first),_vertex_map(x,y,second)
    allowed=set(s for level in y for s in level)
    if any(tuple(sorted({f[v] for v in s}|{g[v] for v in s})) not in allowed
           for level in x for s in level):
        raise ValueError("maps are not contiguous")
    a,b=_pullbacks(x,y,f),_pullbacks(x,y,g)
    _check_chain(dx,dy,a)
    _check_chain(dx,dy,b)
    prism=[]
    for k,level in enumerate(x):
        nxt=y[k+1] if k+1<len(y) else []
        index={s:i for i,s in enumerate(nxt)}
        rows=[]
        for s in level:
            row=[0]*len(nxt)
            for j in range(len(s)):
                verts=[f[v] for v in s[:j+1]]+[g[v] for v in s[j:]]
                face,sign=_oriented(verts)
                if sign:
                    row[index[face]]+=(-1)**j*sign
            rows.append(row)
        prism.append(rc.matrix(len(level),len(nxt),rows))
    for k,(F,G) in enumerate(zip(a,b)):
        lhs=rc._mul(prism[k],dy[k])
        if k:
            lhs=rc._add(lhs,rc._mul(dx[k-1],prism[k-1]))
        rhs=rc.matrix(F["rows"],F["cols"],[[g-f for f,g in zip(u,v)]
                      for u,v in zip(F["entries"],G["entries"])])
        if lhs!=rhs:
            raise ArithmeticError("prism identity failed")
    return {"schema":"simplicial-contiguity/v1","first":first[:],"second":second[:],
            "source_faces":[[list(s) for s in a] for a in x],
            "target_faces":[[list(s) for s in a] for a in y],
            "cochain_prism":[rc._packed(p) for p in prism]}


def verify_contiguity(source,target,first,second,c):
    try:
        return _same(c,contiguity(source,target,first,second))
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError):
        return False


def _compose(x,y,z,f,g):
    F,G=_vertex_map(x,y,f),_vertex_map(y,z,g)
    return [G[F[s[0]]] for s in x[0]]


def equivalence(source,target,forward,backward,source_steps,target_steps):
    """Witness a homotopy equivalence via two explicit contiguity chains.

    Each chain must start at the relevant composite and end at identity.
    Failure to provide such chains is not a non-equivalence proof.
    """
    x,y=_faces(source),_faces(target)
    gf=_compose(x,y,x,forward,backward)
    fg=_compose(y,x,y,backward,forward)
    def chain(facets,levels,steps,start):
        identity=[s[0] for s in levels[0]]
        if (type(steps) is not list or not steps or not _same(steps[0],start)
                or not _same(steps[-1],identity)):
            raise ValueError("wrong homotopy chain endpoints")
        for step in steps:
            _vertex_map(levels,levels,step)
        return [contiguity(facets,facets,a,b) for a,b in zip(steps,steps[1:])]
    sx=chain(source,x,source_steps,gf)
    sy=chain(target,y,target_steps,fg)
    f=transport(source,target,forward)
    g=transport(target,source,backward)
    for a,b in zip(f["degrees"],g["degrees"]):
        A,B=_unpack_matrix(a["induced"]),_unpack_matrix(b["induced"])
        for C in (rc._mul(A,B),rc._mul(B,A)):
            if C!=rc.matrix(C["rows"],C["rows"],[[int(i==j) for j in range(C["rows"])]
                                                for i in range(C["rows"])]):
                raise ArithmeticError("induced maps are not inverse")
    return {"schema":"simplicial-homotopy-equivalence/v1","forward":f,"backward":g,
            "source_chain":sx,"target_chain":sy}


def verify_equivalence(source,target,forward,backward,source_steps,target_steps,c):
    try:
        return _same(c,equivalence(source,target,forward,backward,source_steps,target_steps))
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError):
        return False


def composition(source,middle,target,first,second):
    """Check contravariant functoriality f* g* = (g f)* on all degrees.

    The intermediate harmonic bases are canonical for the oriented
    complex. Zero degrees above each complex's dimension are padded
    explicitly rather than truncating away a possible obstruction.
    """
    x,y,z=_faces(source),_faces(middle),_faces(target)
    composite=_compose(x,y,z,first,second)
    a=transport(source,middle,first)
    b=transport(middle,target,second)
    c=transport(source,target,composite)
    n=max(len(x),len(y),len(z))
    def get(packet,k,rows,cols):
        if k>=len(packet["degrees"]):
            return rc._zeros(rows,cols)
        return _unpack_matrix(packet["degrees"][k]["induced"])
    checks=[]
    for k in range(n):
        # If a complex has no simplices in degree k, its cohomology is zero.
        def betti(packet,key):
            ds=packet[key]["degrees"]
            return ds[k]["betti"] if k<len(ds) else 0
        bx,by,bz=betti(a,"source_cohomology"),betti(a,"target_cohomology"),betti(b,"target_cohomology")
        A,B,C=get(a,k,bx,by),get(b,k,by,bz),get(c,k,bx,bz)
        AB=rc._mul(A,B)
        if AB!=C:
            raise ArithmeticError("contravariant composition mismatch")
        checks.append(rc._packed(AB))
    return {"schema":"simplicial-cohomology-composition/v1",
            "first":a,"second":b,"composite":c,"degree_products":checks}


def verify_composition(source,middle,target,first,second,c):
    try:
        return _same(c,composition(source,middle,target,first,second))
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError):
        return False
