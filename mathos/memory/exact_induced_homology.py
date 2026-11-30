"""Exact induced simplicial homology maps over F2, with replayable witnesses.

Finite computational certificates, not Lean theorems.
"""
from itertools import product
from . import exact_simplicial_homology as h


def _basis(packet, degree):
    reps = packet["invariants"]["cycle_representatives"]
    return reps[degree] if degree < len(reps) else []


def _solve(columns, vector):
    cert = h.reduction(columns)
    h.verify_reduction(columns, cert)
    pivots = {v.bit_length()-1: i for i, v in enumerate(cert["reduced"]) if v}
    mask = 0
    while vector:
        i = pivots.get(vector.bit_length()-1)
        if i is None:
            raise ValueError("vector outside span")
        vector ^= cert["reduced"][i]
        mask ^= cert["change"][i]
    return mask


def _chain_columns(source, target, vertices, degree):
    rows = {f:i for i,f in enumerate(f for f in target if len(f)==degree+1)}
    result = []
    for f in source:
        if len(f) != degree+1:
            continue
        q = tuple(sorted({vertices[v] for v in f}))
        result.append(1 << rows[q] if len(q)==len(f) else 0)
    return result


def _dimensions(source, target):
    return max((len(f) for f in source+target), default=0)


def _binding(source, target, vertices):
    return h._json([source, target, sorted(vertices.items())])


def induced_map(source, target, vertices):
    source, target = h._validate(source), h._validate(target)
    h.verify_simplicial_map(source, target, vertices)
    sp, tp = h.homology(source), h.homology(target)
    degrees = []
    for d in range(_dimensions(source,target)):
        reps, dest = _basis(sp,d), _basis(tp,d)
        incoming = h.boundary_columns(target,d+1)
        chain = _chain_columns(source,target,vertices,d)
        matrix, witnesses = [], []
        for cycle in reps:
            image = h._xor(chain,cycle)
            solution = _solve(tuple(incoming)+tuple(dest),image)
            witnesses.append(solution & ((1<<len(incoming))-1))
            matrix.append(solution >> len(incoming))
        cert = h.reduction(matrix)
        rank = h.verify_reduction(matrix,cert)
        degrees.append({"matrix":matrix,"boundary_witnesses":witnesses,
                        "rank_certificate":cert,"rank":rank,
                        "kernel_dimension":len(reps)-rank,
                        "cokernel_dimension":len(dest)-rank})
    packet = {"binding":_binding(source,target,vertices),"source":sp,
              "target":tp,"degrees":degrees}
    verify_induced_map(source,target,vertices,packet)
    return packet


def verify_induced_map(source, target, vertices, packet):
    source, target = h._validate(source), h._validate(target)
    h.verify_simplicial_map(source,target,vertices)
    if type(packet) is not dict or set(packet)!={"binding","source","target","degrees"}:
        raise ValueError("malformed induced map packet")
    if packet["binding"] != _binding(source,target,vertices):
        raise ValueError("map binding mismatch")
    sp,tp = packet["source"],packet["target"]
    h.verify_homology(source,sp)
    h.verify_homology(target,tp)
    degrees = packet["degrees"]
    if type(degrees) is not list or len(degrees)!=_dimensions(source,target):
        raise ValueError("incorrect degree coverage")
    for d,record in enumerate(degrees):
        if type(record) is not dict or set(record)!={"matrix","boundary_witnesses",
                "rank_certificate","rank","kernel_dimension","cokernel_dimension"}:
            raise ValueError("malformed degree packet")
        reps,dest = _basis(sp,d),_basis(tp,d)
        matrix,witnesses = record["matrix"],record["boundary_witnesses"]
        if type(matrix) is not list or type(witnesses) is not list or len(matrix)!=len(reps) or len(witnesses)!=len(reps):
            raise ValueError("wrong matrix dimensions")
        chain = _chain_columns(source,target,vertices,d)
        incoming = h.boundary_columns(target,d+1)
        for cycle,column,witness in zip(reps,matrix,witnesses):
            # Unique quotient coordinates follow from the verified homology basis.
            if h._xor(chain,cycle)!=h._xor(dest,column)^h._xor(incoming,witness):
                raise ValueError("incorrect image modulo boundaries")
        rank = h.verify_reduction(matrix,record["rank_certificate"])
        for key,value in (("rank",rank),("kernel_dimension",len(reps)-rank),
                          ("cokernel_dimension",len(dest)-rank)):
            if type(record[key]) is not int or record[key]!=value:
                raise ValueError("incorrect map invariant")
    return degrees


def composition(source, middle, target, f, g):
    """Check H(g f)=H(g) H(f), including degenerate simplices."""
    source,middle,target = map(h._validate,(source,middle,target))
    a,b = induced_map(source,middle,f),induced_map(middle,target,g)
    c = induced_map(source,target,{v:g[w] for v,w in f.items()})
    if h._json(a["target"])!=h._json(b["source"]):
        raise ValueError("incompatible middle bases")
    for d in range(max(len(a["degrees"]),len(b["degrees"]),len(c["degrees"]))):
        x,y,z = (p["degrees"][d]["matrix"] if d<len(p["degrees"]) else []
                 for p in (a,b,c))
        if [h._xor(y,column) for column in x]!=z:
            raise ValueError("composition identity failed")
    return c


def persistence_rank(entries, start, end, degree):
    """Replay an inclusion map and check its rank against barcode intervals."""
    if any(type(x) is not int for x in (start,end,degree)) or start>end or degree<0:
        raise ValueError("invalid persistence query")
    entries = h.filtered_complex(entries)
    source = h._validate(h._ordered(f for f,t in entries if t<=start))
    target = h._validate(h._ordered(f for f,t in entries if t<=end))
    packet = induced_map(source,target,{f[0]:f[0] for f in source if len(f)==1})
    barcode = h.verify_persistence(entries,h.persistence(entries))
    expected = sum(b["dimension"]==degree and b["birth"]<=start and
                   (b["death"] is None or end<b["death"]) for b in barcode)
    rank = packet["degrees"][degree]["rank"] if degree<len(packet["degrees"]) else 0
    if rank!=expected:
        raise ValueError("barcode disagrees with inclusion rank")
    return rank


def discover_maps(source,target):
    """Enumerate every simplicial vertex map between two supplied finite complexes.

    Yields exact certificates, including homology isomorphisms; does not
    assert homotopy equivalence. No fixed application-level map count cap.
    """
    source,target = h._validate(source),h._validate(target)
    domain = [f[0] for f in source if len(f)==1]
    codomain = [f[0] for f in target if len(f)==1]
    faces = set(target)
    for values in product(codomain,repeat=len(domain)):
        vertices = dict(zip(domain,values))
        if not all(tuple(sorted({vertices[v] for v in f})) in faces for f in source):
            continue
        packet = induced_map(source,target,vertices)
        isomorphism = all(d["kernel_dimension"]==d["cokernel_dimension"]==0
                          for d in packet["degrees"])
        yield vertices,packet,isomorphism
