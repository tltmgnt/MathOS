"""Conditional physical spectral-gap and finite-energy visibility checks.

Requires a reconstructed positive Hamiltonian and a dense centered
family with exponential bounds to infer a full spectral gap.
Finite sampled correlations alone cannot establish that hypothesis.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack,Grid
from mathos.research.polynomial_forms import _same


def spectral_window(decay_rate,time,zero_time_upper,correlation_lower,energy_budget,bits=64):
    d,t,M,L,B=map(rational,(decay_rate,time,zero_time_upper,correlation_lower,energy_budget))
    if d<=0 or t<=0 or M<=0 or not 0<=L<=M or B<=0 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("positive rate, time, mass bound, budget and consistent correlation lower bound required")
    if max(d,t,B)>1000:
        raise ValueError("rate, time and budget capped at 1000")
    g=Grid(bits)
    high=g.exp(g.box(-B*t))[1]
    # C(t) <= measure([0,B]) + exp(-Bt)*M.
    visible=max(Q(0),L-M*high)
    return {"schema":"conditional-continuum-spectral-window/v1",
            "conditional_dense_family_gap_lower":pack(d),
            "time":pack(t),"energy_budget":pack(B),
            "zero_time_upper":pack(M),"correlation_lower":pack(L),
            "spectral_weight_in_budget_lower":pack(visible),
            "finite_energy_visible_if_input_bounds_hold":visible>0,
            "inconsistent_with_conditional_gap":visible>0 and B<d,
            "dense_family_exponential_decay_established":False,
            "physical_yang_mills_gap_certified":False,
            "scope":"spectral theorem diagnostic, not a reconstruction or proof of supplied correlation bounds"}


def verify_window(decay_rate,time,zero_time_upper,correlation_lower,energy_budget,bits,c):
    try:
        return _same(c,spectral_window(decay_rate,time,zero_time_upper,correlation_lower,energy_budget,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
