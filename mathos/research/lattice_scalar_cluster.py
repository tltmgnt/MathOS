"""Interacting real scalar model on Z^2: independent exponential magnitudes
and ferromagnetic Ising signs, with bond weight 1+r sign(x) sign(y).
No ordinary gradient-squared or continuum Phi4 action is asserted.
"""
from fractions import Fraction as Q
from math import factorial
from mathos.research.analytic_intervals import rational,pack,Grid
from mathos.research.polynomial_forms import _same


def rate(r):
    r=rational(r)
    if not 0<=r<1:
        raise ValueError("bond parameter in [0,1) required")
    return r


def geometry(shape):
    if (type(shape) is not list or len(shape)!=2 or
            any(type(x) is not int or not 1<=x<=16 for x in shape) or shape[0]*shape[1]>16):
        raise ValueError("open rectangle of at most 16 sites required")
    V=[(i,j) for i in range(shape[0]) for j in range(shape[1])]
    ix={v:i for i,v in enumerate(V)}
    E=[(ix[v],ix[w]) for v in V for w in ((v[0]+1,v[1]),(v[0],v[1]+1)) if w in ix]
    return V,E


def _moment_data(shape,r,insertions):
    V,E=geometry(shape)
    if type(insertions) is not list or len(insertions)>16:
        raise ValueError("at most sixteen [site,degree] insertions required")
    parity=0
    degrees={}
    for row in insertions:
        if (type(row) is not list or len(row)!=2 or type(row[0]) is not int or
                not 0<=row[0]<len(V) or type(row[1]) is not int or not 0<=row[1]<=16):
            raise ValueError("valid site and degree required")
        i,d=row
        parity^=(d%2)<<i
        degrees[i]=degrees.get(i,0)+d
    if sum(degrees.values())>32:
        raise ValueError("total degree cap 32")
    # Exact high temperature expansion: DP by odd-degree vertex mask.
    A={0:Q(1)}
    for i,j in E:
        b=(1<<i)|(1<<j)
        B=A.copy()
        for k,v in A.items():
            B[k^b]=B.get(k^b,Q(0))+r*v
        A=B
    Z=A[0]
    num=A.get(parity,Q(0))
    if not 0<=num<=Z:
        raise ArithmeticError("sign correlation bound failed")
    magnitude=1
    for d in degrees.values():
        magnitude*=factorial(d)
    return V,E,Z,num,magnitude


def moment(shape,bond_rate,insertions):
    r=rate(bond_rate)
    V,E,Z,num,M=_moment_data(shape,r,insertions)
    return {"schema":"lattice-sign-amplitude-moment/v1","shape":shape[:],"rate":pack(r),
            "insertions":insertions,"sites":len(V),"bonds":len(E),
            "normalized_partition":pack(Z),"sign_moment":pack(num/Z),
            "amplitude_moment_factor":M,"scalar_moment":pack(M*num/Z),
            "scope":"free boundary, real scalar Laplace reference with sign-only interaction"}


def verify_moment(shape,bond_rate,insertions,c):
    try:
        return _same(c,moment(shape,bond_rate,insertions))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def comparison(bond_rate,support_size,boundary_distance,separation):
    r=rate(bond_rate)
    if (any(type(x) is not int or not 1<=x<=100000 for x in
            (support_size,boundary_distance,separation))):
        raise ValueError("positive support size and graph distances required")
    a=4*r
    if a>=1:
        raise ValueError("strict high temperature condition 4*r<1 required")
    # One neighbor sign flip has conditional TV <= tanh(J)=r.
    # Dobrushin comparison: sum_{n>=d} C^n row <= a^d/(1-a).
    boundary=min(Q(1),support_size*a**boundary_distance/(1-a))
    corr=min(Q(1),support_size*a**separation/(1-a))
    return {"schema":"lattice-scalar-thermodynamic-limit/v1","rate":pack(r),
            "support_size":support_size,"boundary_distance":boundary_distance,
            "separation":separation,"influence_row_sum":pack(a),
            "local_marginal_tv_upper":pack(boundary),
            "unit_oscillation_covariance_upper":pack(corr),
            "distinct_site_scalar_two_point_upper":pack(min(Q(1),4*corr)),
            "time_decay_rate_lower":pack(1-a),
            "unique_infinite_volume_gibbs":True,
            "positive_lattice_transfer_gap_via_reflection":True,
            "continuum_gap_certified":False}


def verify_comparison(bond_rate,support_size,boundary_distance,separation,c):
    try:
        return _same(c,comparison(bond_rate,support_size,boundary_distance,separation))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def infinite_moment(shape,bond_rate,insertions):
    r=rate(bond_rate)
    V,E,Z,num,M=_moment_data(shape,r,insertions)
    sites={i for i,d in insertions if d}
    d=min((min(V[i][0]+1,V[i][1]+1,shape[0]-V[i][0],shape[1]-V[i][1]) for i in sites),default=1)
    b=comparison(r,max(1,len(sites)),d,1)
    from mathos.research.analytic_intervals import unpack
    e=2*M*unpack(b["local_marginal_tv_upper"]) if sites else Q(0)
    v=M*num/Z
    return {"schema":"lattice-scalar-infinite-moment/v1","finite":moment(shape,r,insertions),
            "distance_to_exterior":d,"moment_error_upper":pack(e),
            "infinite_moment_interval":list(map(pack,(max(-M,v-e),min(M,v+e)))),
            "comparison":b}


def verify_infinite_moment(shape,bond_rate,insertions,c):
    try:
        return _same(c,infinite_moment(shape,bond_rate,insertions))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def reflection(bond_rate,width,masks):
    """Two time slices of width <=4; arbitrary sign-character combinations."""
    from mathos.research import rational_cohomology as rc
    from mathos.research.operator_states import _psd
    r=rate(bond_rate)
    if type(width) is not int or not 1<=width<=4:
        raise ValueError("width 1..4 required")
    n=1<<width
    if type(masks) is not list or not 1<=len(masks)<=16 or any(type(m) is not int or not 0<=m<n for m in masks):
        raise ValueError("1..16 sign character masks required")
    D=[]
    for x in range(n):
        w=Q(1)
        for j in range(width-1):
            w*=1+r*(-1)**(((x>>j)^(x>>(j+1)))&1)
        D.append(w)
    K=rc.matrix(n,n,[[(1+r)**(width-(x^y).bit_count())*(1-r)**(x^y).bit_count()/n for y in range(n)] for x in range(n)])
    Z=sum(D[x]*K["entries"][x][y]*D[y] for x in range(n) for y in range(n))/n
    if Z!=_moment_data([2,width],r,[])[2]:
        raise ArithmeticError("slab partition mismatch")
    W=rc.matrix(n,len(masks),[[D[x]*(-1)**((x&m).bit_count()) for m in masks] for x in range(n)])
    G=rc._mul(rc._transpose(W),rc._mul(K,W))
    G=rc.matrix(len(masks),len(masks),[[v/(n*Z) for v in row] for row in G["entries"]])
    return {"schema":"scalar-sign-slab-reflection/v1","width":width,"masks":masks[:],
            "partition":pack(Z),"reflection_gram":rc._packed(G),"psd":_psd(G),
            "temporal_eigenvalues_by_mask":[pack(r**m.bit_count()) for m in range(n)],
            "scope":"exact finite sign-character reflection form; independent magnitudes factor under reflection"}


def verify_reflection(bond_rate,width,masks,c):
    try:
        return _same(c,reflection(bond_rate,width,masks))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
