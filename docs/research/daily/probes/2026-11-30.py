"""Exact/bounded replay for the 2026-11-30 seven-track notebook.

These are finite controls and symbolic identities, not Millennium proofs.
"""
from fractions import Fraction
from itertools import combinations, product
from math import atanh


def rh():
    a = Fraction(1, 4)
    degree3 = 2 * (2 * (2**2 - 1)) ** 2 - 2 * a*a*(a*a + 1)**2
    degree5 = -2 * a*a*(a*a + 1)**2*(a*a + 4)**2
    return {"degree3_square_sum": str(degree3), "degree5_square_sum": str(degree5)}


def pnp():
    rows = []
    for k in range(6):
        determines = True
        for seen in combinations(range(5), k):
            table = {}
            for bits in product((0, 1), repeat=5):
                key = tuple(bits[i] for i in seen)
                table.setdefault(key, set()).add(sum(bits) % 2)
            determines &= all(len(v) == 1 for v in table.values())
        rows.append((k, determines))
    return rows


def navier_stokes():
    # u=(sin z, cos z, 0): div u=0, Delta u=-u, (u.grad)u=0.
    return {"divergence": 0, "laplacian_multiplier": -1,
            "advection": [0, 0, 0], "amplitude": "exp(-nu*t)"}


def yang_mills():
    # Two-state positive transfer matrix [[1,a],[a,1]].
    return [(L, 2 * atanh(1 / L)) for L in (2, 4, 8, 16, 32)]


def hodge():
    # On P1 x P1, f^2=g^2=0 and f.g=1; H=f+g, alpha=f-g.
    return {"H_dot_alpha": 0, "alpha_squared": -2,
            "intersection_determinant": -1}


def bsd():
    counts = {}
    for p in (5, 7, 11, 13):
        count = 1
        for x in range(p):
            rhs = (x**3 - 2) % p
            count += sum((y*y - rhs) % p == 0 for y in range(p))
        counts[p] = {"points": count, "a_p": p + 1 - count}
    # P=(3,5) on y^2=x^3-2; Lutz-Nagell necessary divisibility fails.
    return {"point_check": 5**2 == 3**3 - 2, "y2_divides_discriminant": 1728 % 25 == 0,
            "local_counts": counts}


def poincare():
    # Round S3: Ric=2/R^2 g and Ricci flow gives d(R^2)/dt=-4.
    return {"d_R2_dt": -4, "extinction_time_over_R0_squared": Fraction(1, 4),
            "scalar_curvature_times_R2": 6}


if __name__ == "__main__":
    for name, fn in (("Riemann", rh), ("P-versus-NP", pnp),
                     ("Navier-Stokes", navier_stokes), ("Yang-Mills", yang_mills),
                     ("Hodge", hodge), ("Birch-Swinnerton-Dyer", bsd),
                     ("Poincare", poincare)):
        print(name, fn())
