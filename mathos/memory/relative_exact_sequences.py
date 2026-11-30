"""Exact finite GF(2) relative homology and long exact sequences.

Input is a coordinate subcomplex of a finite chain complex. All maps
are bound to independently verified homology representatives.
"""
from . import rank_factorization as rf
from . import split_chain_certificates as sc


def _restrict(x,indices):
    return sum(((x>>j)&1)<<i for i,j in enumerate(indices))


def _degree(dims,ds,d):
    return (dims[d-1] if d else 0,dims[d],ds[d],
            ds[d+1] if d+1<len(dims) else [])


def _pair(dims,ds,subsets):
    sc._chain_inputs(dims,ds)
    if type(subsets) is not list or len(subsets)!=len(dims):
        raise ValueError("wrong subcomplex coverage")
    complements = []
    for n,indices in zip(dims,subsets):
        if (type(indices) is not list or any(type(i) is not int or not 0<=i<n for i in indices)
                or indices!=sorted(set(indices))):
            raise ValueError("invalid coordinate subset")
        complements.append([i for i in range(n) if i not in indices])
    sub,rel = [],[]
    for d,columns in enumerate(ds):
        a = subsets[d-1] if d else []
        q = complements[d-1] if d else []
        if any(_restrict(columns[j],q) for j in subsets[d]):
            raise ValueError("not a subcomplex")
        sub.append([_restrict(columns[j],a) for j in subsets[d]])
        rel.append([_restrict(columns[j],q) for j in complements[d]])
    return [len(x) for x in subsets],sub,[len(x) for x in complements],rel,complements


def _maps(ds,subsets,complements,d):
    # Chain inclusion, quotient, and differential of the canonical lift.
    inc = [1<<j for j in subsets[d]]
    q = [(_restrict(1<<j,complements[d])) for j in range(len(ds[d]))]
    delta = [_restrict(ds[d][j],subsets[d-1]) for j in complements[d]] if d else []
    return inc,q,delta


def _basis(dims,ds,packets,d):
    return sc.verify_local(*_degree(dims,ds,d),packets[d])["basis"]


def _map(source,target,sd,td,columns):
    dims,ds,packets = source
    tdim,tds,tp = target
    return [sc.cycle_coordinates(*_degree(tdim,tds,td),tp[td],rf._apply(columns,x))
            for x in _basis(dims,ds,packets,sd)]


def _verify_map(source,target,sd,td,columns,records):
    dims,ds,packets = source
    tdim,tds,tp = target
    src = _basis(dims,ds,packets,sd)
    dest = _basis(tdim,tds,tp,td)
    if type(records) is not list or len(records)!=len(src):
        raise ValueError("wrong map coverage")
    for x,w in zip(src,records):
        if type(w) is not dict or set(w)!={"coordinates","boundary_lift"}:
            raise ValueError("malformed map witness")
        image = rf._apply(columns,x)
        _,_,A,D = _degree(tdim,tds,td)
        if rf._apply(A,image):
            raise ValueError("noncycle image")
        if image!=rf._apply(dest,w["coordinates"])^rf._apply(D,w["boundary_lift"]):
            raise ValueError("map witness mismatch")
    return [w["coordinates"] for w in records]


def _sequence(a,x,q,maps):
    # Ordered H_top(A), H_top(X), H_top(X,A), H_(top-1)(A), ...
    dimensions,arrows = [],[]
    for d in reversed(range(len(a))):
        dimensions.extend([a[d],x[d],q[d]])
        arrows.extend([[w["coordinates"] for w in maps[d]["inclusion"]],
                       [w["coordinates"] for w in maps[d]["quotient"]]])
        if d:
            arrows.append([w["coordinates"] for w in maps[d]["connecting"]])
    return dimensions,arrows


def _exact_args(dimensions,arrows,i):
    return (dimensions[i+1] if i+1<len(dimensions) else 0,dimensions[i],
            arrows[i] if i<len(arrows) else [0]*dimensions[i],
            arrows[i-1] if i else [])


def sequence_certificate(dims,ds,subsets):
    ad,ab,qd,qb,complements = _pair(dims,ds,subsets)
    ap,xp,qp = [sc.chain_certificate(d,b) for d,b in ((ad,ab),(dims,ds),(qd,qb))]
    a,x,q = (ad,ab,ap),(dims,ds,xp),(qd,qb,qp)
    maps = []
    for d in range(len(dims)):
        inc,proj,delta = _maps(ds,subsets,complements,d)
        maps.append({"inclusion":_map(a,x,d,d,inc),
                     "quotient":_map(x,q,d,d,proj),
                     "connecting":_map(q,a,d,d-1,delta) if d else []})
    betti = [sc.verify_chain(*c) for c in (a,x,q)]
    sizes,arrows = _sequence(*betti,maps)
    exact = [sc.local_certificate(*_exact_args(sizes,arrows,i)) for i in range(len(sizes))]
    packet = {"sub":ap,"ambient":xp,"relative":qp,"maps":maps,"exactness":exact}
    verify_sequence(dims,ds,subsets,packet)
    return packet


def verify_sequence(dims,ds,subsets,packet):
    ad,ab,qd,qb,complements = _pair(dims,ds,subsets)
    if type(packet) is not dict or set(packet)!={"sub","ambient","relative","maps","exactness"}:
        raise ValueError("malformed sequence packet")
    a,x,q = (ad,ab,packet["sub"]),(dims,ds,packet["ambient"]),(qd,qb,packet["relative"])
    betti = [sc.verify_chain(*c) for c in (a,x,q)]
    maps = packet["maps"]
    if type(maps) is not list or len(maps)!=len(dims):
        raise ValueError("wrong sequence degree coverage")
    for d,row in enumerate(maps):
        if type(row) is not dict or set(row)!={"inclusion","quotient","connecting"}:
            raise ValueError("wrong map fields")
        inc,proj,delta = _maps(ds,subsets,complements,d)
        _verify_map(a,x,d,d,inc,row["inclusion"])
        _verify_map(x,q,d,d,proj,row["quotient"])
        if d:
            _verify_map(q,a,d,d-1,delta,row["connecting"])
            # Changing a relative cycle by a relative boundary changes
            # the lifted differential by a boundary in the subcomplex.
            if d+1<len(dims):
                _,_,next_delta = _maps(ds,subsets,complements,d+1)
                if rf._multiply(delta,qb[d+1])!=rf._multiply(ab[d],next_delta):
                    raise ValueError("connecting map does not descend")
        elif row["connecting"]!=[]:
            raise ValueError("negative degree map must be empty")
    sizes,arrows = _sequence(*betti,maps)
    certs = packet["exactness"]
    if type(certs) is not list or len(certs)!=len(sizes):
        raise ValueError("wrong exactness coverage")
    for i,cert in enumerate(certs):
        if sc.verify_local(*_exact_args(sizes,arrows,i),cert)["betti"]!=0:
            raise ValueError("sequence is not exact")
    return {"sub_betti":betti[0],"ambient_betti":betti[1],"relative_betti":betti[2],
            "dimensions":sizes,"arrows":arrows}


def lean_examples(dims,ds,subsets,packet):
    result = verify_sequence(dims,ds,subsets,packet)
    sizes,arrows = result["dimensions"],result["arrows"]
    def mat(rows,cols):
        entries = [(i,j) for j,c in enumerate(cols) for i in range(rows) if c>>i&1]
        expr = " || ".join(f"(i.val == {i} && j.val == {j})" for i,j in entries)
        body = f"if {expr} then 1 else 0" if expr else "0"
        return f"((fun i j => {body}) : Matrix (Fin {rows}) (Fin {len(cols)}) (ZMod 2))"
    examples = []
    for i,cert in enumerate(packet["exactness"]):
        m,n,A,D = _exact_args(sizes,arrows,i)
        split = sc.verify_local(m,n,A,D,cert)
        args = [mat(m,A),mat(n,D),mat(len(D),split["U"]),mat(n,split["S"])]
        examples.append("example : MathOS.ExactSequence.check "+"\n  ".join(args)+" = true := by decide\n")
    return "\n".join(examples)
