"""Flat SU(2) torus representations and exact adjoint deformation complexes.

Unit quaternions are supplied with rational coordinates (scalar first).
The classification is for flat holonomy representations modulo conjugacy,
not for arbitrary nonflat connections or instanton moduli.
"""
from fractions import Fraction as Q
from itertools import combinations
from math import comb
from mathos.research import rational_cohomology as rc
from mathos.research.homogeneous_gauge_flow import dot,cross,scale
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _read(rows):
    if type(rows) is not list or not 2<=len(rows)<=4 or any(type(q) is not list or len(q)!=4 for q in rows):
        raise ValueError("2..4 unit quaternion holonomies required")
    H=[tuple(map(rational,q)) for q in rows]
    if any(dot(q,q)!=1 for q in H):
        raise ValueError("unit quaternion required")
    if any(any(cross(a[1:],b[1:])) for a,b in combinations(H,2)):
        raise ValueError("flat torus holonomies must commute")
    return H


def _id():
    return rc.matrix(3,3,[[int(i==j) for j in range(3)] for i in range(3)])


def _reflection(v):
    q=dot(v,v)
    return rc.matrix(3,3,[[int(i==j)-2*v[i]*v[j]/q for j in range(3)] for i in range(3)])


def _adjoint(q):
    s,v=q[0],q[1:]
    columns=[]
    for j in range(3):
        e=tuple(Q(int(i==j)) for i in range(3))
        w=cross(v,e)
        columns.append([(s*s-dot(v,v))*e[i]+2*v[i]*v[j]+2*s*w[i] for i in range(3)])
    R=rc.matrix(3,3,[list(row) for row in zip(*columns)])
    if rc._mul(rc._transpose(R),R)!=_id():
        raise ArithmeticError("adjoint orthogonality failed")
    return R


def orbit(first,second):
    A,B=_read(first),_read(second)
    if len(A)!=len(B):
        raise ValueError("same lattice dimension required")
    u,v=[a[1:] for a in A],[b[1:] for b in B]
    G=lambda X:[[dot(a,b) for b in X] for a in X]
    eq=[q[0] for q in A]==[q[0] for q in B] and G(u)==G(v)
    R=None
    if eq:
        R=_id()
        j=next((j for j,a in enumerate(u) if any(a)),None)
        if j is not None and u[j]!=v[j]:
            a,b=u[j],v[j]
            w=next(cross(b,e) for e in ((1,0,0),(0,1,0),(0,0,1)) if any(cross(b,e)))
            R=rc._mul(_reflection(w),_reflection(tuple(x-y for x,y in zip(a,b))))
        cols=lambda X:rc.matrix(3,len(X),[list(row) for row in zip(*X)])
        r=R["entries"]
        if (rc._mul(R,cols(u))!=cols(v) or rc._mul(rc._transpose(R),R)!=_id()
                or dot(r[0],cross(r[1],r[2]))!=1):
            raise ArithmeticError("proper rotation witness failed")
    return {"schema":"flat-su2-holonomy-orbit/v1","equivalent":eq,
            "first":[list(map(pack,q)) for q in A],"second":[list(map(pack,q)) for q in B],
            "adjoint_rotation":rc._packed(R) if R is not None else None,
            "scope":"simultaneous SU(2) conjugacy of commuting holonomies; SO(3) witness lifts under SU(2) double cover"}


def verify_orbit(first,second,c):
    try:
        return _same(c,orbit(first,second))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def deformation(holonomies):
    H=_read(holonomies)
    d=len(H)
    I=_id()
    R=[_adjoint(q) for q in H]
    T=[rc.matrix(3,3,[[r["entries"][i][j]-I["entries"][i][j] for j in range(3)] for i in range(3)]) for r in R]
    if any(rc._mul(a,b)!=rc._mul(b,a) for a,b in combinations(T,2)):
        raise ArithmeticError("commuting adjoint operators required")
    faces=[list(combinations(range(d),k)) for k in range(d+1)]
    maps=[]
    for U,V in zip(faces,faces[1:]):
        ix={s:j for j,s in enumerate(U)}
        rows=[[Q(0)]*(3*len(U)) for _ in range(3*len(V))]
        for j,s in enumerate(V):
            for k,i in enumerate(s):
                p=ix[s[:k]+s[k+1:]]
                for a in range(3):
                    for b in range(3):
                        rows[3*j+a][3*p+b]=(-1)**k*T[i]["entries"][a][b]
        maps.append(rc.matrix(3*len(V),3*len(U),rows))
    C=rc.cohomology([3*len(s) for s in faces],maps)
    central=all(not any(q[1:]) for q in H)
    fixed=3 if central else 1
    expected=[fixed*comb(d,k) for k in range(d+1)]
    if [x["betti"] for x in C["degrees"]]!=expected:
        raise ArithmeticError("adjoint local-system cohomology mismatch")
    # Every noncentral holonomy has a common fixed axis. On the
    # orthogonal plane (R-I)^T(R-I)=4|Im q|^2 times identity.
    gap=4*sum(dot(q[1:],q[1:]) for q in H)
    L=rc._zeros(3,3)
    for t in T:
        L=rc._add(L,rc._mul(rc._transpose(t),t))
    if not central:
        v=next(q[1:] for q in H if any(q[1:]))
        expected_L=rc.matrix(3,3,[[gap*(int(i==j)-v[i]*v[j]/dot(v,v)) for j in range(3)] for i in range(3)])
        if L!=expected_L:
            raise ArithmeticError("transverse spectral formula failed")
    elif L!=rc._zeros(3,3):
        raise ArithmeticError("central Laplacian mismatch")
    return {"schema":"flat-su2-adjoint-deformation/v1","holonomies":[list(map(pack,q)) for q in H],
            "adjoint_actions":list(map(rc._packed,R)),"cohomology":C,
            "stabilizer_lie_dimension":fixed,"infinitesimal_deformation_dimension":expected[1],
            "obstruction_space_dimension":expected[2],
            "scalar_cellular_laplacian":rc._packed(L),
            "positive_cellular_eigenvalue":pack(gap) if gap else None,
            "central_stratum":central,
            "scope":"cellular adjoint local system of flat torus; H1 infinitesimal only, H2 possible obstructions, no general moduli smoothness"}


def verify_deformation(holonomies,c):
    try:
        return _same(c,deformation(holonomies))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
