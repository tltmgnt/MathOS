"""Exact temporal lattice Gaussian transfer and physical scaling bounds.

A single spatial mode has positive squared frequency omega_squared.
Temporal mesh a, covariance A exp(-E |n| a), with
E=2 asinh(a omega/2)/a and A=1/(2 omega sqrt(1+(a omega/2)^2)).
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack
from mathos.research.theta_gamma import _sqrt
from mathos.research.polynomial_forms import _same


def _sqrt_box(g,x):
    return _sqrt(g,x[0])[0],_sqrt(g,x[1])[1]


def transfer(omega_squared,spacing,steps,bits=64):
    w,a=map(rational,(omega_squared,spacing))
    if not Q(1,16)<=w<=4096 or not Q(1,1000000)<=a<=4 or type(steps) is not int or not 0<=steps<=1000000 or type(bits) is not int or not 32<=bits<=128:
        raise ValueError("bounded frequency, positive temporal mesh, steps and precision required")
    g=Grid(bits)
    omega=_sqrt_box(g,g.box(w))
    s=_sqrt_box(g,g.box(1+a*a*w/4))
    amp=g.div(g.box(1),g.scale_by(g.mul(omega,s),2))
    free=g.div(g.box(1),g.scale_by(omega,2))
    # asinh(x)=log(x+sqrt(1+x^2)); monotone integral bounds
    # x/sqrt(1+x^2) <= asinh x <= x, x-x^3/6 <= asinh x.
    err=a*a*omega[1]**3/24
    E=(max(Q(0),omega[0]/s[1],omega[0]-err),omega[1])
    # Positive root r=(sqrt(1+x^2)-x)^2, use reciprocal
    # to avoid cancellation. r+r^-1=2+a^2*w.
    root=g.add(s,g.scale_by(omega,a/2))
    r=g.div(g.box(1),g.square(root))
    r=max(Q(0),r[0]),min(Q(1),r[1])
    t=a*steps
    # Avoid huge powers; the energy bounds give the same covariance.
    cov=g.mul(amp,g.exp(g.scale_by(E,-t)))
    cont=g.mul(free,g.exp(g.scale_by(omega,-t)))
    # |A-A0| <= a^2 omega/16; |exp(-t E)-exp(-t omega)| <= t*(omega-E).
    bound=a*a*omega[1]/16+free[1]*t*err
    if cov[0]>cont[1]+bound or cov[1]<cont[0]-bound:
        raise ArithmeticError("temporal scaling comparison failed")
    return {"schema":"massive-gaussian-temporal-scaling/v1","omega_squared":pack(w),
            "spacing":pack(a),"steps":steps,"physical_time":pack(t),
            "physical_energy_interval":list(map(pack,E)),"continuum_energy_interval":list(map(pack,omega)),
            "energy_error_upper":pack(err),"one_step_transfer_interval":list(map(pack,r)),
            "lattice_amplitude_interval":list(map(pack,amp)),
            "lattice_covariance_interval":list(map(pack,cov)),
            "continuum_covariance_interval":list(map(pack,cont)),
            "covariance_error_upper":pack(bound),
            "reflection_positivity_by_rank_one_mode_factor":True,
            "scope":"free Gaussian mode, temporal continuum limit with fixed positive physical frequency"}


def verify_transfer(omega_squared,spacing,steps,bits,c):
    try:
        return _same(c,transfer(omega_squared,spacing,steps,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def scale_obstruction(excited_ratio_upper,spacing,energy_budget):
    r,a,B=map(rational,(excited_ratio_upper,spacing,energy_budget))
    if not 0<r<1 or a<=0 or B<0:
        raise ValueError("strict positive contraction, positive spacing, nonnegative energy budget required")
    # -log r >= 1-r. If a B < 1-r, no represented
    # non-vacuum positive transfer eigenvalue can have E<=B.
    lower=(1-r)/a
    return {"schema":"fixed-ratio-physical-scaling-obstruction/v1",
            "excited_ratio_upper":pack(r),"spacing":pack(a),"energy_budget":pack(B),
            "physical_energy_lower":pack(lower),"excludes_excitation_in_budget":lower>B,
            "fixed_strict_ratio_diverges_under_refinement":True,
            "scope":"conditional on the same uniform normalized spectral ratio across meshes; not a general non-Abelian no-go theorem"}


def verify_obstruction(excited_ratio_upper,spacing,energy_budget,c):
    try:
        return _same(c,scale_obstruction(excited_ratio_upper,spacing,energy_budget))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
