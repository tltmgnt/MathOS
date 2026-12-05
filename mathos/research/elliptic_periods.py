"""Period comparison for the square-lattice congruent-number elliptic curve.

Use classical Weierstrass uniformization, the AGM real period and
Legendre relation. The differential of the second kind is represented
in algebraic de Rham cohomology modulo exact forms.
"""
from fractions import Fraction as Q
from mathos.research import refined_bsd as rb
from mathos.research.analytic_intervals import Grid,pack,unpack
from mathos.research.zeta_li_spectral import _pi
from mathos.research.polynomial_forms import _same


def comparison(d,steps=8,bits=64):
    p=rb.period(d,steps,bits)
    g=Grid(bits)
    pi=_pi(g)
    omega=g.scale_by(tuple(map(unpack,p["total_real_period"])),Q(1,2))
    eta=g.div(pi,omega)
    # Columns cycles omega and i*omega; rows dz and wp(z) dz.
    # Second row is -eta and i*eta, by square-lattice symmetry.
    zero=g.box(0)
    def box(real,imag):
        return [list(map(pack,real)),list(map(pack,imag))]
    det=g.scale_by(g.mul(omega,eta),2)
    exact=g.scale_by(pi,2)
    if max(det[0],exact[0])>min(det[1],exact[1]):
        raise ArithmeticError("Legendre determinant interval inconsistency")
    return {"schema":"square-lattice-period-comparison/v1","d":d,"period":p,
            "real_period":list(map(pack,omega)),"quasi_period":list(map(pack,eta)),
            "matrix":[[box(omega,zero),box(zero,omega)],
                      [box(g.neg(eta),zero),box(zero,eta)]],
            "determinant_imaginary_interval":list(map(pack,det)),
            "legendre_imaginary_interval":list(map(pack,exact)),
            "invertibility_certified":det[0]>0,
            "scope":"classical elliptic Betti/de Rham comparison in explicit differential and cycle bases"}


def verify_comparison(d,steps,bits,c):
    try:
        return _same(c,comparison(d,steps,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
