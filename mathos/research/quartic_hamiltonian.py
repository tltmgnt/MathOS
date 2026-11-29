"""Infinite-time constructive quartic oscillator via Gaussian Feynman-Kac.

H0=m times the number operator on L2(standard Gaussian).
H is the closed form sum H0+lambda*(x^2-3)^2.
Min-max and the classical Feynman-Kac theorem are dependencies.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack
from mathos.research.theta_gamma import _sqrt
from mathos.research.polynomial_forms import _same


def gap(mass,coupling,buffer,separator,bits=64):
    m,l,B,t=map(rational,(mass,coupling,buffer,separator))
    if m<=0 or l<0 or B<0 or t<0 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("positive mass, nonnegative coupling/times and valid precision required")
    if 6*l>=m:
        raise ValueError("small-coupling gap estimate requires 6*lambda<m")
    g=Grid(bits)
    delta=m-6*l
    # Trial vector 1, <V>=6, so E0<=6lambda; H>=H0.
    # Ground overlap alpha^2>=1-E0/m.
    a2=1-6*l/m
    a=_sqrt(g,a2)[0]
    if a<=0:
        raise ValueError("ground overlap unresolved at supplied precision")
    # || normalized e^(-BH)1 - psi0 || <= 2 e^(-B delta)/alpha.
    e=min(Q(2),2*g.exp(g.box(-B*delta))[1]/a)
    # For a bounded block insertion operator of norm <=1,
    # divide <v,A v> by <v,e^-LH v> after ground shift.
    # denominator >= alpha^2 (normalized v has overlap >=alpha).
    boundary=min(Q(2),4*e/a2)
    cluster=g.exp(g.box(-t*delta))[1]
    return {"schema":"quartic-oscillator-gap/v1","mass":pack(m),"coupling":pack(l),
            "ground_energy_interval":[pack(0),pack(6*l)],
            "first_excited_energy_lower":pack(m),"gap_lower":pack(delta),
            "ground_overlap_squared_lower":pack(a2),"buffer_time":pack(B),
            "normalized_boundary_vector_error_upper":pack(e),
            "bounded_block_expectation_error_upper":pack(boundary),
            "separator_time":pack(t),"centered_unit_observable_cluster_upper":pack(cluster),
            "compact_resolvent_by_form_comparison":True,
            "scope":"one-dimensional Euclidean time scalar quartic oscillator; classical form-sum, min-max and Feynman-Kac dependencies"}


def verify_gap(mass,coupling,buffer,separator,bits,c):
    try:
        return _same(c,gap(mass,coupling,buffer,separator,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
