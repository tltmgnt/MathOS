"""Split finite GF(2) chain certificates.

For D: F2^p -> F2^n and A: F2^n -> F2^m, with A D = 0,
certify a direct sum of boundaries, homology representatives and a
complement to cycles. The verifier does not rerun the pivot search.
"""
from . import rank_factorization as rf


def _zero(cols):
    return not any(cols)


def _add(a,b):
    if len(a)!=len(b):
        raise ValueError("incompatible column count")
    return [x^y for x,y in zip(a,b)]


def _inputs(m,n,A,D):
    rf._matrix(m,A)
    rf._matrix(n,D)
    if len(A)!=n:
        raise ValueError("wrong outgoing dimension")
    if not _zero(rf._multiply(A,D)):
        raise ValueError("not a chain complex")


def _projection(P,Q,start,end):
    mask = ((1<<end)-1)^((1<<start)-1)
    return [rf._apply(P,q&mask) for q in Q]


def local_certificate(m,n,A,D):
    _inputs(m,n,A,D)
    out,inc = rf.factorize(m,A),rf.factorize(n,D)
    a,b = out["rank"],inc["rank"]
    # I+R C projects onto the outgoing kernel over F2.
    cycles = _add(rf._identity(n),rf._multiply(out["R"],out["C"]))
    extension = rf.factorize(n,inc["B"]+cycles)["B"]
    H = extension[b:]
    P = inc["B"]+H+out["R"]
    Q = rf.factorize(n,P)["L"]
    packet = {"outgoing":out,"incoming":inc,"P":P,"Q":Q}
    verify_local(m,n,A,D,packet)
    return packet


def verify_local(m,n,A,D,packet):
    _inputs(m,n,A,D)
    if type(packet) is not dict or set(packet)!={"outgoing","incoming","P","Q"}:
        raise ValueError("malformed chain packet")
    out,inc = packet["outgoing"],packet["incoming"]
    a,b = rf.verify(m,A,out),rf.verify(n,D,inc)
    h = n-a-b
    if h<0:
        raise ValueError("negative quotient dimension")
    P,Q = rf._matrix(n,packet["P"]),rf._matrix(n,packet["Q"])
    if len(P)!=n or len(Q)!=n:
        raise ValueError("wrong basis shape")
    if rf._multiply(P,Q)!=rf._identity(n) or rf._multiply(Q,P)!=rf._identity(n):
        raise ValueError("basis not invertible")
    if P[:b]!=inc["B"] or P[b+h:]!=out["R"]:
        raise ValueError("basis not bound to boundary and complement witnesses")
    if not _zero(rf._multiply(A,P[:b+h])):
        raise ValueError("noncycle in quotient basis")
    E = _projection(P,Q,0,b)
    F = _projection(P,Q,b,b+h)
    G = _projection(P,Q,b+h,n)
    U = rf._multiply(inc["R"],[q&((1<<b)-1) for q in Q])
    S = rf._multiply(out["R"],out["L"])
    if _add(_add(E,F),G)!=rf._identity(n):
        raise ValueError("projection coverage failed")
    if rf._multiply(D,U)!=E or rf._multiply(S,A)!=G:
        raise ValueError("split equations failed")
    if rf._multiply(E,D)!=D or not _zero(rf._multiply(F,D)):
        raise ValueError("boundary projection failed")
    if not _zero(rf._multiply(A,E)) or not _zero(rf._multiply(A,F)):
        raise ValueError("cycle projection failed")
    for i,M in enumerate((E,F,G)):
        for j,N in enumerate((E,F,G)):
            if rf._multiply(M,N)!=(M if i==j else [0]*n):
                raise ValueError("projection orthogonality failed")
    return {"rank_out":a,"rank_in":b,"betti":h,
            "basis":P[b:b+h],"E":E,"F":F,"G":G,"U":U,"S":S}


def cycle_coordinates(m,n,A,D,packet,x):
    result = verify_local(m,n,A,D,packet)
    rf._matrix(n,[x])
    if rf._apply(A,x):
        raise ValueError("not a cycle")
    b,h = result["rank_in"],result["betti"]
    coordinates = (rf._apply(packet["Q"],x)>>b)&((1<<h)-1)
    lift = rf._apply(result["U"],x)
    if rf._apply(D,lift)^rf._apply(result["basis"],coordinates)!=x:
        raise ValueError("cycle reconstruction failed")
    return {"coordinates":coordinates,"boundary_lift":lift}


def _chain_inputs(dimensions,boundaries):
    if type(dimensions) is not list or type(boundaries) is not list or len(dimensions)!=len(boundaries):
        raise ValueError("wrong chain degree coverage")
    if any(type(n) is not int or n<0 for n in dimensions):
        raise ValueError("invalid dimension")
    for d,n in enumerate(dimensions):
        rf._matrix(dimensions[d-1] if d else 0,boundaries[d])
        if len(boundaries[d])!=n:
            raise ValueError("wrong chain column count")


def chain_certificate(dimensions,boundaries):
    _chain_inputs(dimensions,boundaries)
    packets = [local_certificate(dimensions[d-1] if d else 0,n,boundaries[d],
                  boundaries[d+1] if d+1<len(dimensions) else [])
               for d,n in enumerate(dimensions)]
    verify_chain(dimensions,boundaries,packets)
    return packets


def verify_chain(dimensions,boundaries,packets):
    _chain_inputs(dimensions,boundaries)
    if type(packets) is not list or len(packets)!=len(dimensions):
        raise ValueError("wrong certificate degree coverage")
    results = [verify_local(dimensions[d-1] if d else 0,n,boundaries[d],
                boundaries[d+1] if d+1<len(dimensions) else [],packets[d])
               for d,n in enumerate(dimensions)]
    betti = [r["betti"] for r in results]
    if sum((-1)**d*n for d,n in enumerate(dimensions))!=sum((-1)**d*b for d,b in enumerate(betti)):
        raise ValueError("Euler characteristic mismatch")
    return betti


def lean_example(m,n,A,D,packet):
    result = verify_local(m,n,A,D,packet)
    def mat(rows,cols):
        entries = [(i,j) for j,c in enumerate(cols) for i in range(rows) if c>>i&1]
        expr = " || ".join(f"(i.val == {i} && j.val == {j})" for i,j in entries)
        body = f"if {expr} then 1 else 0" if expr else "0"
        return f"((fun i j => {body}) : Matrix (Fin {rows}) (Fin {len(cols)}) (ZMod 2))"
    args = [mat(m,A),mat(n,D),mat(n,result["E"]),mat(n,result["F"]),
            mat(n,result["G"]),mat(len(D),result["U"]),mat(n,result["S"])]
    return "example : MathOS.ChainSplit.check "+"\n  ".join(args)+" = true := by decide\n"
