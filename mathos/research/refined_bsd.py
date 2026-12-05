"""Refined BSD invariant comparison in the odd squarefree congruent family.

The quotient is an analytic BSD prediction, not a proof of the Sha order.
Classical Tate algorithm steps, AGM period formula and Kummer exact
sequence are stated dependencies.
"""
from fractions import Fraction as Q
from math import prod
from mathos.research import congruent_lfunction as lf, split_two_descent as sd
from mathos.research import elliptic_torsion_extensions as et, canonical_heights as ch
from mathos.research import rank_one_saturation as rs
from mathos.research.analytic_intervals import Grid,pack,unpack
from mathos.research.theta_gamma import _sqrt
from mathos.research.zeta_li_spectral import _pi
from mathos.research.polynomial_forms import _same


def period(d,steps=8,bits=64):
    lf._data(d)
    if type(steps) is not int or not 0<=steps<=32 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("AGM steps 0..32 and precision 24..128 required")
    g=Grid(bits)
    a,b=_sqrt(g,Q(2*d)),_sqrt(g,Q(d))
    for _ in range(steps):
        ab=g.mul(a,b)
        a,b=g.scale_by(g.add(a,b),Q(1,2)),(_sqrt(g,ab[0])[0],_sqrt(g,ab[1])[1])
    agm=(b[0],a[1])
    omega=g.div(g.scale_by(_pi(g),2),agm)
    return {"schema":"congruent-real-period/v1","d":d,"steps":steps,"bits":bits,
            "agm_interval":list(map(pack,agm)),"total_real_period":list(map(pack,omega)),
            "real_components":2,"minimal_differential":"dx/(2y)"}


def verify_period(d,steps,bits,c):
    try:
        return _same(c,period(d,steps,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def local_invariants(d):
    E,N,_=lf._data(d)
    # At 2 translate the singular point x=1 to zero.
    a2,a4,a6=3,3-d*d,1-d*d
    b8=4*a2*a6-a4*a4
    if a6%4 or b8%4 or b8%8==0:
        raise ArithmeticError("type III Tate step failed")
    rows=[{"prime":2,"discriminant_valuation":6,"kodaira":"III",
           "translated_a2_a4_a6":[a2,a4,a6],"translated_b8":b8,"tamagawa":2}]
    for p in sd._primes(d):
        u=d//p
        roots=[0,u%p,(-u)%p]
        if len(set(roots))!=3:
            raise ArithmeticError("split I0* Tate polynomial failed")
        rows.append({"prime":p,"discriminant_valuation":6,"kodaira":"I0*",
                     "tate_cubic_roots":sorted(roots),"tamagawa":4})
    return {"schema":"congruent-tate-local-invariants/v1","curve":E,"conductor":N,
            "discriminant":64*d**6,"globally_minimal":True,"bad_primes":rows,
            "tamagawa_product":prod(r["tamagawa"] for r in rows),
            "scope":"restricted Tate algorithm branches; not a general local reduction engine"}


def verify_local(d,c):
    try:
        return _same(c,local_invariants(d))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def sha_two_bound(d,points,local_tests):
    lf._data(d)
    a=sd.rank_bounds([-d,0,d],points,local_tests)
    k=a["candidate_count"].bit_length()-1
    upper=k-2-a["rank_lower"]
    return {"schema":"congruent-sha-two-torsion-bound/v1","descent":a,
            "selmer_dimension_upper":k,"sha_two_torsion_dimension_upper":upper,
            "sha_two_torsion_trivial":upper==0,"sha_finiteness_certified":False,
            "scope":"classical Kummer exact sequence, finite necessary local sieve only"}


def verify_sha_two(d,points,local_tests,c):
    try:
        return _same(c,sha_two_bound(d,points,local_tests))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def compare(d,points,local_tests,primes,terms=64,depth=5,bits=64,end=24,subdivisions=32):
    E,_,_=lf._data(d)
    rank=lf.compare_rank(d,points,local_tests,terms,bits,end,subdivisions)
    torsion=et.torsion_subgroup(E,[None,[-d,0],[0,0],[d,0]],primes)
    reg=ch.regulator(d,points,depth,bits)
    R=tuple(map(unpack,reg["determinant_interval"]))
    r=rank["analytic"]["analytic_rank"]
    basis=(r==0 and points==[] and rank["rank_equality_certified"])
    sat=None
    if r==1 and len(points)==1 and rank["rank_equality_certified"]:
        sat=rs.saturate(d,points[0],local_tests,primes,min(depth,4),bits)
        basis=sat["full_basis_certified"]
    omega=period(d,8,bits)
    local=local_invariants(d)
    sha=sha_two_bound(d,points,local_tests)
    out={"schema":"congruent-refined-bsd-comparison/v1","rank":rank,
         "torsion":torsion,"period":omega,"local":local,"regulator":reg,
         "saturation":sat,"full_basis_certified":basis,"sha_two":sha,
         "sha_order_prediction_interval":None,"compatible_positive_square_orders":None,
         "actual_sha_order_certified":False,"refined_bsd_certified":False}
    if not (basis and torsion["full_torsion_certified"] and R[0]>0):
        return out
    g=Grid(bits)
    L=tuple(map(unpack,rank["analytic"]["interval"]))
    O=tuple(map(unpack,omega["total_real_period"]))
    den=g.scale_by(g.mul(O,R),local["tamagawa_product"])
    v=g.div(g.scale_by(L,torsion["order"]**2),den)
    from math import isqrt
    low=max(1,v[0].__ceil__())
    high=v[1].__floor__()
    start=isqrt(low)
    if start*start<low:
        start+=1
    stop=isqrt(max(0,high))
    squares=None if stop-start>1024 else [j*j for j in range(start,stop+1)
        if not sha["sha_two_torsion_trivial"] or j%2]
    return dict(out,sha_order_prediction_interval=list(map(pack,v)),
                compatible_positive_square_orders=squares)


def verify_comparison(d,points,local_tests,primes,terms,depth,bits,end,subdivisions,c):
    try:
        return _same(c,compare(d,points,local_tests,primes,terms,depth,bits,end,subdivisions))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
