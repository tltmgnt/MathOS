"""Finite mod-two cohomology operations with replayable quotient witnesses.

Cup-i via the parity-split face formula; Bockstein via signed integer
coboundaries of binary lifts. No Lean certification is asserted.
"""
from itertools import combinations
from math import comb
from . import exact_simplicial_homology as h
from . import exact_cohomology_rings as r


def _mask(faces,d,value):
    h._xor([0]*len(r._degree(faces,d)),value)


def _delete(face,indices):
    removed = set(indices)
    return tuple(v for j,v in enumerate(face) if j not in removed)


def cup_i(faces,p,a,q,b,i):
    """Higher cup product on normalized ordered simplicial cochains.

    For an n-simplex choose n-i deleted indices u_j in increasing order
    (j starts at one). Split by parity of u_j+j into two deletion sets.
    """
    faces = h._validate(faces)
    if any(type(d) is not int or d<0 for d in (p,q)) or type(i) is not int:
        raise ValueError("invalid cup-i degree")
    _mask(faces,p,a)
    _mask(faces,q,b)
    if i<0 or i>min(p,q) or not a or not b:
        return 0
    n = p+q-i
    left = {f:j for j,f in enumerate(r._degree(faces,p))}
    right = {f:j for j,f in enumerate(r._degree(faces,q))}
    result = 0
    for index,face in enumerate(r._degree(faces,n)):
        parity = 0
        for u in combinations(range(n+1),n-i):
            even = [v for j,v in enumerate(u,1) if (v+j)%2==0]
            odd = [v for j,v in enumerate(u,1) if (v+j)%2==1]
            if len(even)!=n-p or len(odd)!=n-q:
                continue
            parity ^= (a>>left[_delete(face,even)]&1)&(b>>right[_delete(face,odd)]&1)
        result |= parity<<index
    return result


def _cocycle(faces,d,a):
    if type(d) is not int or d<0:
        raise ValueError("invalid cochain degree")
    _mask(faces,d,a)
    if h._xor(r._delta(faces,d),a):
        raise ValueError("cochain is not a cocycle")


def square(faces,d,k,a):
    faces = h._validate(faces)
    _cocycle(faces,d,a)
    if type(k) is not int or k<0:
        raise ValueError("invalid square index")
    return 0 if k>d else cup_i(faces,d,a,d,a,d-k)


def bockstein(faces,d,a):
    """Connecting map of 0 -> F2 -> Z/4 -> F2 -> 0."""
    faces = h._validate(faces)
    _cocycle(faces,d,a)
    index = {f:j for j,f in enumerate(r._degree(faces,d))}
    result = 0
    for j,face in enumerate(r._degree(faces,d+1)):
        total = sum(sign*(a>>index[sub]&1) for sub,sign in h.signed_boundary(face).items())
        if total%2:
            raise ValueError("integer lift has odd differential")
        result |= ((total//2)%2)<<j
    return result


def _basis(packet,d):
    b = packet["ring"]["basis"]
    return b[d] if 0<=d<len(b) else []


def _apply(packet,d,k,a):
    h._xor([0]*len(_basis(packet,d)),a)
    if k>d or d>=len(packet["squares"]):
        return 0
    return h._xor([w["coordinates"] for w in packet["squares"][d][k]],a)


def _coords(faces,packet,d,a):
    return r._coordinates(faces,d,_basis(packet,d),a)


def _check(faces,packet,d,a,w):
    return r._check_coordinates(faces,d,_basis(packet,d),a,w)


def operations(faces):
    faces = h._validate(faces)
    ring = r.ring(faces)
    packet = {"ring":ring,"squares":[],"bockstein":[]}
    for d,basis in enumerate(ring["basis"]):
        packet["squares"].append([[_coords(faces,packet,d+k,square(faces,d,k,a))
                                    for a in basis] for k in range(d+1)])
        packet["bockstein"].append([_coords(faces,packet,d+1,bockstein(faces,d,a))
                                    for a in basis])
    verify_operations(faces,packet)
    return packet


def _check_descent(faces,packet,d):
    """Check quadratic cross terms and exact-cochain images on generators.

    The cocycle space is spanned by quotient representatives and incoming
    coboundaries. Cup-i is bilinear, so pairwise cross terms suffice.
    """
    basis = _basis(packet,d)
    incoming = r._delta(faces,d-1)
    gens = basis+list(incoming)
    for k in range(d+1):
        for a in incoming:
            if _coords(faces,packet,d+k,square(faces,d,k,a))["coordinates"]:
                raise ValueError("square does not kill a coboundary")
        for a,b in combinations(gens,2):
            cross = cup_i(faces,d,a,d,b,d-k)^cup_i(faces,d,b,d,a,d-k)
            if _coords(faces,packet,d+k,cross)["coordinates"]:
                raise ValueError("square additivity fails modulo coboundaries")


def _check_identities(packet):
    ring = packet["ring"]
    basis = ring["basis"]
    elements = [(d,1<<i) for d,b in enumerate(basis) for i in range(len(b))]
    top = len(basis)-1
    for d,a in elements:
        if _apply(packet,d,0,a)!=a:
            raise ValueError("Sq0 identity failed")
        if _apply(packet,d,d,a)!=r._multiply(ring,d,a,d,a):
            raise ValueError("top square identity failed")
        if _apply(packet,d+1,1,_apply(packet,d,1,a)):
            raise ValueError("Sq1 square is nonzero")
        # Adem relations for all degree-compatible indices.
        for b in range(1,top-d+1):
            for c in range(1,min(2*b,top-d-b+1)):
                lhs = _apply(packet,d+b,c,_apply(packet,d,b,a))
                rhs = 0
                for j in range(c//2+1):
                    if comb(b-j-1,c-2*j)%2:
                        rhs ^= _apply(packet,d+j,c+b-j,_apply(packet,d,j,a))
                if lhs!=rhs:
                    raise ValueError("Adem relation failed")
        for e,b in elements:
            ab = r._multiply(ring,d,a,e,b)
            for k in range(max(0,top-d-e)+1):
                lhs = _apply(packet,d+e,k,ab)
                rhs = 0
                for j in range(k+1):
                    rhs ^= r._multiply(ring,d+j,_apply(packet,d,j,a),
                                        e+k-j,_apply(packet,e,k-j,b))
                if lhs!=rhs:
                    raise ValueError("Cartan identity failed")


def verify_operations(faces,packet):
    faces = h._validate(faces)
    if type(packet) is not dict or set(packet)!={"ring","squares","bockstein"}:
        raise ValueError("malformed operation packet")
    r.verify_ring(faces,packet["ring"])
    n = len(packet["ring"]["basis"])
    if any(type(packet[key]) is not list or len(packet[key])!=n for key in ("squares","bockstein")):
        raise ValueError("wrong degree coverage")
    for d in range(n):
        basis = _basis(packet,d)
        rows = packet["squares"][d]
        if type(rows) is not list or len(rows)!=d+1:
            raise ValueError("wrong square coverage")
        for k,row in enumerate(rows):
            if type(row) is not list or len(row)!=len(basis):
                raise ValueError("wrong square basis coverage")
            for a,w in zip(basis,row):
                _check(faces,packet,d+k,square(faces,d,k,a),w)
        beta = packet["bockstein"][d]
        if type(beta) is not list or len(beta)!=len(basis):
            raise ValueError("wrong Bockstein coverage")
        for i,(a,w) in enumerate(zip(basis,beta)):
            value = _check(faces,packet,d+1,bockstein(faces,d,a),w)
            if value!=_apply(packet,d,1,1<<i):
                raise ValueError("Bockstein and Sq1 disagree")
        _check_descent(faces,packet,d)
    _check_identities(packet)
    return packet


def verify_naturality(source,target,vertices,source_ops,target_ops,pullback):
    """Check contravariant square and Bockstein naturality on target bases."""
    source,target = h._validate(source),h._validate(target)
    verify_operations(source,source_ops)
    verify_operations(target,target_ops)
    r.verify_pullback(source,target,vertices,pullback)
    if h._json(source_ops["ring"])!=h._json(pullback["source"]) or h._json(target_ops["ring"])!=h._json(pullback["target"]):
        raise ValueError("incompatible ring bases")
    for d,basis in enumerate(target_ops["ring"]["basis"]):
        for i in range(len(basis)):
            a = 1<<i
            image = r._apply(pullback,d,a)
            for k in range(d+1):
                if r._apply(pullback,d+k,_apply(target_ops,d,k,a))!=_apply(source_ops,d,k,image):
                    raise ValueError("square naturality failed")
            # Both Bockstein matrices were independently verified equal to Sq1.
    return True
