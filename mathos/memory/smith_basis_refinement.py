"""Explicit integral Smith basis and quotient certificates.

Generation reuses the elementary-operation engine; replay checks integer
matrix identities and inverse witnesses without rerunning Smith search.
"""
from . import exact_integral_homology as ih


def identity(n):
    return [[int(i==j) for j in range(n)] for i in range(n)]


def multiply(a,m,k,b,n):
    a,b = ih._matrix(a,m,k),ih._matrix(b,k,n)
    return [[sum(a[i][t]*b[t][j] for t in range(k))
             for j in range(n)] for i in range(m)]


def _mv(a,m,n,x):
    if type(x) is not list or len(x)!=n or any(type(t) is not int for t in x):
        raise ValueError("invalid integer vector")
    return [row[0] for row in multiply(a,m,n,[[t] for t in x],1)]


def _diag(m,n,diagonal):
    if type(diagonal) is not list or len(diagonal)!=min(m,n):
        raise ValueError("invalid diagonal size")
    prior = 1
    stopped = False
    for x in diagonal:
        if type(x) is not int or x<0 or (x and (stopped or x%prior)):
            raise ValueError("invalid Smith invariant factors")
        if x:
            prior = x
        else:
            stopped = True
    return [[diagonal[i] if i==j else 0 for j in range(n)] for i in range(m)]


def verify_basis(rows,m,n,packet):
    a = ih._matrix(rows,m,n)
    if type(packet) is not dict or set(packet)!={"diagonal","U","Ui","V","Vi"}:
        raise ValueError("invalid basis certificate")
    S = _diag(m,n,packet["diagonal"])
    U,Ui = [ih._matrix(packet[k],m,m) for k in ("U","Ui")]
    V,Vi = [ih._matrix(packet[k],n,n) for k in ("V","Vi")]
    for B,C,d in ((U,Ui,m),(V,Vi,n)):
        if multiply(B,d,d,C,d)!=identity(d) or multiply(C,d,d,B,d)!=identity(d):
            raise ValueError("integer inverse identity failed")
    if multiply(multiply(U,m,m,a,n),m,n,V,n)!=S:
        raise ValueError("Smith basis equation failed")
    return sum(x!=0 for x in packet["diagonal"])


def basis_certificate(rows,m,n,transcript=None):
    transcript = ih.smith(rows,m,n) if transcript is None else transcript
    diagonal,_ = ih.verify_smith(rows,m,n,transcript)
    U,Ui,V,Vi = identity(m),identity(m),identity(n),identity(n)
    for op in transcript["operations"]:
        axis = op[0]
        if axis=="r":
            ih._apply(U,m,m,op)
        else:
            ih._apply(V,n,n,op)
    for op in reversed(transcript["operations"]):
        inv = list(op)
        if inv[1]=="add":
            inv[4] = -inv[4]
        if inv[0]=="r":
            ih._apply(Ui,m,m,inv)
        else:
            ih._apply(Vi,n,n,inv)
    packet = {"diagonal":diagonal,"U":U,"Ui":Ui,"V":V,"Vi":Vi}
    verify_basis(rows,m,n,packet)
    return packet


def _local(A,m,n,D,p):
    A,D = ih._matrix(A,m,n),ih._matrix(D,n,p)
    if any(x for row in multiply(A,m,n,D,p) for x in row):
        raise ValueError("nonzero chain square")
    return A,D


def _kernel_image(A,m,n,D,p,first):
    rank = verify_basis(A,m,n,first)
    transported = multiply(first["Vi"],n,n,D,p)
    if any(x for row in transported[:rank] for x in row):
        raise ValueError("incoming map outside kernel")
    return rank,transported[rank:]


def quotient_certificate(A,m,n,D,p):
    A,D = _local(A,m,n,D,p)
    first = basis_certificate(A,m,n)
    r,image = _kernel_image(A,m,n,D,p,first)
    packet = {"outgoing":first,"kernel_image":basis_certificate(image,n-r,p)}
    verify_quotient(A,m,n,D,p,packet)
    return packet


def verify_quotient(A,m,n,D,p,packet):
    A,D = _local(A,m,n,D,p)
    if type(packet) is not dict or set(packet)!={"outgoing","kernel_image"}:
        raise ValueError("malformed quotient certificate")
    r,image = _kernel_image(A,m,n,D,p,packet["outgoing"])
    second = packet["kernel_image"]
    s = verify_basis(image,n-r,p,second)
    if ih.rational_rank(A,m,n)!=r or ih.rational_rank(D,n,p)!=s:
        raise ValueError("independent rank mismatch")
    return {"kernel_rank":n-r,"free_rank":n-r-s,
            "torsion":[x for x in second["diagonal"] if x>1]}


def cycle_coordinates(A,m,n,D,p,packet,x):
    verify_quotient(A,m,n,D,p,packet)
    A,D = _local(A,m,n,D,p)
    if any(_mv(A,m,n,x)):
        raise ValueError("not a cycle")
    first,second = packet["outgoing"],packet["kernel_image"]
    r = sum(t!=0 for t in first["diagonal"])
    transformed = _mv(first["Vi"],n,n,x)
    if any(transformed[:r]):
        raise ValueError("not in integral kernel coordinates")
    coords = _mv(second["U"],n-r,n-r,transformed[r:])
    residues = list(coords)
    lifts = [0]*p
    for i,d in enumerate(second["diagonal"]):
        if d:
            lifts[i],residues[i] = divmod(coords[i],d)
    rep = _mv(first["V"],n,n,[0]*r+_mv(second["Ui"],n-r,n-r,residues))
    lift = _mv(second["V"],p,p,lifts)
    if [a+b for a,b in zip(rep,_mv(D,n,p,lift))]!=x:
        raise ValueError("boundary reconstruction failed")
    s = sum(t!=0 for t in second["diagonal"])
    return {"torsion":[residues[i] for i,d in enumerate(second["diagonal"]) if d>1],
            "free":residues[s:],"representative":rep,"boundary_lift":lift}


def lean_example(rows,m,n,packet):
    verify_basis(rows,m,n,packet)
    def mat(a,h,w):
        a = ih._matrix(a,h,w)
        entries = [(i,j,a[i][j]) for i in range(h) for j in range(w) if a[i][j]]
        body = "".join(f"if i.val == {i} && j.val == {j} then ({x} : Int) else "
                       for i,j,x in entries)+"0"
        return f"((fun i j => {body}) : Matrix (Fin {h}) (Fin {w}) Int)"
    args = [mat(rows,m,n),mat(_diag(m,n,packet["diagonal"]),m,n),
            mat(packet["U"],m,m),mat(packet["Ui"],m,m),
            mat(packet["V"],n,n),mat(packet["Vi"],n,n)]
    return "example : MathOS.SmithBasis.check "+"\n  ".join(args)+" = true := by decide\n"
