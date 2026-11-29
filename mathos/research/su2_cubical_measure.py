"""Strong-coupling fundamental-character Wilson expansion on open boxes.

Weight prod_p (1+c tr U_p), 0<=c<1/2, is a positive truncated
character action, not the exponential Wilson action. Center parity
eliminates inadmissible surface terms. Remaining Haar networks are
integrated exactly up to a declared cutoff, with an absolute tail.
"""
from fractions import Fraction as Q
from mathos.research import cubical_z2_gauge as cg
from mathos.research import su2_haar_network as hn
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _data(shape,coefficient,cutoff):
    V,E,P=cg.geometry(shape)
    c=rational(coefficient)
    if not 0<=c<Q(1,2) or type(cutoff) is not int or not 0<=cutoff<=6:
        raise ValueError("coefficient in [0,1/2) and cutoff 0..6 required")
    piv,K=cg._eliminate([p[3] for p in P])
    if len(piv)!=len(E)-len(V)+1 or len(K)>16:
        raise ArithmeticError("boundary rank or enumeration cap failed")
    return P,c,piv,cg._span(K),hn.plaquette_words(shape)


def _series(P,c,piv,span,words,insertions,cutoff):
    b=0
    for j in insertions:
        b^=P[j][3]
    w=cg._solve(piv,b)
    sums=[Q(0)]*(len(P)+1)
    counts=[0]*(len(P)+1)
    tail=Q(0)
    exact=Q(0)
    integrated=0
    for k in span:
        s=k^w
        n=s.bit_count()
        counts[n]+=1
        if n>cutoff:
            tail+=(2*c)**n*2**len(insertions)
        elif c or n==0:
            rows=[words[i] for i in range(len(P)) if s>>i&1]+[words[i] for i in insertions]
            v,_=hn._integral(rows)
            if abs(v)>2**len(rows):
                raise ArithmeticError("Haar network exceeds character bound")
            sums[n]+=v
            exact+=c**n*v
            integrated+=1
    return {"parity_admissible_counts":counts,
            "integrated_coefficients_through_cutoff":list(map(pack,sums[:cutoff+1])),
            "partial_sum":pack(exact),"absolute_tail_upper":pack(tail),
            "networks_integrated":integrated},exact,tail


def measure(shape,coefficient,insertions=None,cutoff=6):
    P,c,piv,span,words=_data(shape,coefficient,cutoff)
    insertions=[] if insertions is None else insertions
    if (type(insertions) is not list or len(insertions)>2
            or any(type(i) is not int or not 0<=i<len(P) for i in insertions)):
        raise ValueError("at most two valid plaquette trace insertions required")
    Z,z,e=_series(P,c,piv,span,words,[],cutoff)
    lo=max((1-2*c)**len(P),z-e)
    hi=z+e
    if not 0<lo<=hi:
        raise ArithmeticError("partition enclosure invalid")
    N,v,d=_series(P,c,piv,span,words,insertions,cutoff)
    ratios=[a/b for a in (v-d,v+d) for b in (lo,hi)]
    lower=max(-2**len(insertions),min(ratios))
    upper=min(2**len(insertions),max(ratios))
    if lower>upper:
        raise ArithmeticError("observable enclosure invalid")
    return {"schema":"su2-cubical-character-enclosure/v1","shape":shape[:],
            "coefficient":pack(c),"cutoff":cutoff,"plaquette_count":len(P),
            "partition_expansion":Z,"partition_interval":list(map(pack,(lo,hi))),
            "insertions":insertions[:],"numerator_expansion":N,
            "trace_expectation_interval":list(map(pack,(lower,upper))),
            "exact_partition":not e,"exact_expectation":lower==upper,
            "scope":"finite positive fundamental-character action; omitted parity-admissible terms bounded absolutely"}


def verify_measure(shape,coefficient,insertions,cutoff,c):
    try:
        return _same(c,measure(shape,coefficient,insertions,cutoff))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def cube_correlation(coefficient):
    c=rational(coefficient)
    P,_,_,_,_=_data([1,1,1],c,6)
    # On the unit cube all six faces form the only nonempty
    # parity-closed surface. Integrate this actual network.
    from mathos.research.analytic_intervals import unpack
    a=measure([1,1,1],c,[0],6)
    b=measure([1,1,1],c,[0,1],6)
    Z=1+c**6/16
    m=(c+c**5/16)/Z
    j=(c*c+c**4/16)/Z
    if (list(map(unpack,a["partition_interval"]))!=[Z,Z]
            or list(map(unpack,a["trace_expectation_interval"]))!=[m,m]
            or list(map(unpack,b["trace_expectation_interval"]))!=[j,j]):
        raise ArithmeticError("cube Haar correlation identity failed")
    cov=j-m*m
    if cov!=c**4*(1-c*c)**2/(16*Z*Z):
        raise ArithmeticError("cube covariance identity failed")
    return {"schema":"su2-cube-generated-correlation/v1","coefficient":pack(c),
            "partition":pack(Z),"single_trace_mean":pack(m),"two_trace_mean":pack(j),
            "connected_correlation":pack(cov),
            "independent_plaquette_model_excluded":cov>0,
            "scope":"exact connected correlation for two distinct faces of an open SU2 cube"}


def verify_correlation(coefficient,c):
    try:
        return _same(c,cube_correlation(coefficient))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
