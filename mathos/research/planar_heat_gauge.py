"""Exact planar nonabelian heat-kernel scaling and conditional universality.

Open planar SU2/SU3 lattice with heat time kappa*cell_area. Independent
plaquette coordinates in tree gauge give exact heat convolution.
Not a four-dimensional continuum measure or physical mass gap.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack,Grid
from mathos.research.polynomial_forms import _same
from mathos.research import compact_haar_characters as hc
from mathos.research import compact_heat_kernel as hk


def _parameters(n,label,kappa,cell_area,cells,bits):
    hc._group(n)
    k=hc._label(n,label)
    K,a=map(rational,(kappa,cell_area))
    if K<=0 or a<=0 or type(cells) is not int or cells<1:
        raise ValueError("positive intensity, area and integer cells required")
    hk._bits(bits)
    return K,a,hk._casimir(n,k)


def wilson(n,label,kappa,cell_area,cells,bits=48):
    K,a,C=_parameters(n,label,kappa,cell_area,cells,bits)
    A=a*cells
    t=K*A
    return {"schema":"planar-heat-wilson/v1","group":n,"label":label,
            "kappa":pack(K),"cell_area":pack(a),"cells":cells,"area":pack(A),
            "plaquette_time":pack(K*a),"total_heat_time":pack(t),"casimir":pack(C),
            "physical_tension":pack(K*C),
            "wilson_interval":list(map(pack,hk._exp(-t*C,bits))),"bits":bits,
            "scope":"open planar heat-kernel action, exact area scaling"}


def verify_wilson(n,label,kappa,cell_area,cells,bits,c):
    try:
        return _same(c,wilson(n,label,kappa,cell_area,cells,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def refinement(n,label,kappa,cell_area,cells,side,bits=48):
    if type(side) is not int or side<1:
        raise ValueError("positive block side required")
    K,a,C=_parameters(n,label,kappa,cell_area,cells,bits)
    coarse=wilson(n,label,K,a,cells,bits)
    fine=wilson(n,label,K,a/(side*side),cells*side*side,bits)
    if coarse["wilson_interval"]!=fine["wilson_interval"]:
        raise ArithmeticError("exact heat refinement mismatch")
    return {"schema":"planar-heat-refinement/v1","block_side":side,
            "coarse":coarse,"fine":fine,"block_heat_time":pack(K*a)}


def verify_refinement(n,label,kappa,cell_area,cells,side,bits,c):
    try:
        return _same(c,refinement(n,label,kappa,cell_area,cells,side,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def universality(n,label,kappa,cell_area,cells,rate,local_error_coefficient,bits=48):
    """Conditional sector comparison: a supplied central probability's
    real Fourier multiplier r in [0,1] must satisfy
    |r-exp(-kappa*C*a)| <= L*a^2. Check by interval inclusion
    (a conservative sufficient test), not an inference of existence
    of a compact-group law from a single multiplier.
    """
    K,a,C=_parameters(n,label,kappa,cell_area,cells,bits)
    r,L=map(rational,(rate,local_error_coefficient))
    if not 0<=r<=1 or L<0:
        raise ValueError("rate in [0,1] and nonnegative coefficient required")
    lo,hi=hk._exp(-K*C*a,bits)
    err=L*a*a
    ok=max(abs(r-lo),abs(r-hi))<=err
    target=wilson(n,label,K,a,cells,bits)
    return {"schema":"planar-conditional-sector-universality/v1","target":target,
            "rate":pack(r),"local_error_coefficient":pack(L),"local_error_upper":pack(err),
            "local_interval_test_passed":ok,"wilson_power":pack(r**cells),
            "global_error_upper":pack(cells*err) if ok else None,
            "law_existence_verified":False,"full_measure_universality_verified":False}


def verify_universality(n,label,kappa,cell_area,cells,rate,local_error_coefficient,bits,c):
    try:
        return _same(c,universality(n,label,kappa,cell_area,cells,rate,local_error_coefficient,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def physical_gap(n,kappa,step):
    """Heat convolution Markov Hamiltonian -log(T_h)/h=kappa Casimir.
    First nontrivial Casimir is the fundamental (and its dual in SU3).
    Uniform gap in this group-valued 0+1D Markov model only.
    """
    hc._group(n)
    K,h=map(rational,(kappa,step))
    if K<=0 or h<=0:
        raise ValueError("positive intensity and step required")
    C=hk._casimir(n,1 if n==2 else (1,0))
    return {"schema":"compact-heat-physical-gap/v1","group":n,"kappa":pack(K),
            "step":pack(h),"heat_time":pack(K*h),"gap":pack(K*C),
            "vacuum_multiplicity":1,"first_excited_multiplicity":4 if n==2 else 18,
            "physical_4d_gauge_gap_certified":False}


def verify_gap(n,kappa,step,c):
    try:
        return _same(c,physical_gap(n,kappa,step))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
