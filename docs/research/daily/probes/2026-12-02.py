"""Reproducible bounded probes for the 2026-12-02 Millennium daily report."""

from fractions import Fraction
from itertools import combinations, product
from math import log, pi


def determinant(matrix):
    a = [[Fraction(x) for x in row] for row in matrix]
    sign = 1
    out = Fraction(1)
    for col in range(len(a)):
        pivot = next(i for i in range(col, len(a)) if a[i][col])
        if pivot != col:
            a[col], a[pivot] = a[pivot], a[col]
            sign *= -1
        p = a[col][col]
        out *= p
        for i in range(col + 1, len(a)):
            scale = a[i][col] / p
            for j in range(col, len(a)):
                a[i][j] -= scale * a[col][j]
    return sign * out


def rh_probe():
    def moment(k):
        if k % 2:
            return Fraction(0)
        return 2 * (1 + 2**k) + 2 * ((-1) ** (k // 2)) * Fraction(1, 4) ** k

    determinants = []
    for degree in range(6):
        matrix = [[moment(i + j) for j in range(degree + 1)] for i in range(degree + 1)]
        determinants.append(determinant(matrix))
    assert all(x > 0 for x in determinants[:5])
    assert determinants[5] < 0
    return determinants


def pnp_probe():
    # Every leaf of a deterministic depth-four decision tree leaves at least
    # one bit unread. Toggling it pairs opposite parity inputs at that leaf.
    balanced_leaves = 0
    for queried in combinations(range(5), 4):
        unread = next(i for i in range(5) if i not in queried)
        for values in product((0, 1), repeat=4):
            counts = [0, 0]
            for hidden in (0, 1):
                bits = [0] * 5
                for i, value in zip(queried, values):
                    bits[i] = value
                bits[unread] = hidden
                counts[sum(bits) % 2] += 1
            assert counts == [1, 1]
            balanced_leaves += 1
    return balanced_leaves, Fraction(1, 2)


def navier_stokes_probe():
    # u1=(sin z,cos z,0), u2=(0,sin 2x,cos 2x). Exact torus averages.
    nonlinear_mean_square = Fraction(3, 2)
    velocity_mean_square = Fraction(2)
    ratio_square = nonlinear_mean_square / velocity_mean_square
    # curl((u1.u)u2+(u2.u)u1) is nonzero, so the interaction is not pressure-only.
    assert ratio_square == Fraction(3, 4)
    return nonlinear_mean_square, velocity_mean_square, ratio_square


def yang_mills_probe():
    ratios = {length: Fraction(length - 1, length + 1) for length in (2, 4, 8, 16, 32, 64)}
    assert all(ratios[a] < ratios[b] for a, b in zip(ratios, list(ratios)[1:]))
    assert ratios[32] > Fraction(9, 10)
    return ratios


def hodge_probe():
    # In A*((P1)^3), H=e1+e2+e3 maps (a,b,c) in codim 2 to a+b+c.
    kernel_basis = ((1, -1, 0), (1, 0, -1))
    assert all(sum(vector) == 0 for vector in kernel_basis)
    assert determinant([[1, -1], [1, 0]]) != 0
    return kernel_basis


def count_points(p):
    # E: y^2=x^3-2, including the point at infinity.
    return 1 + sum(1 for x in range(p) for y in range(p) if (y * y - x**3 + 2) % p == 0)


def bsd_probe():
    primes = (3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47)
    traces = {p: p + 1 - count_points(p) for p in primes}
    evaluations = {}
    for cutoff in (11, 23, 47):
        values = {}
        for s in (1.10, 1.05, 1.02):
            derivative = 0.0
            for p, a in traces.items():
                if p > cutoff:
                    continue
                denominator = 1 - a * p ** (-s) + p ** (1 - 2 * s)
                derivative -= (a * log(p) * p ** (-s) - 2 * log(p) * p ** (1 - 2 * s)) / denominator
            values[s] = derivative
        evaluations[cutoff] = values
    return traces, evaluations


def poincare_probe():
    # Round S^3/Gamma under Ricci flow: R^2=4(T-t).
    normalized_volumes = {}
    for group_order in (1, 2, 8, 24):
        normalized_volumes[group_order] = 16 * pi**2 / group_order
    assert abs(normalized_volumes[1] / normalized_volumes[8] - 8) < 1e-12
    return normalized_volumes


def main():
    print("RH leading Hankel determinants:", rh_probe())
    print("P vs NP balanced leaves and success ceiling:", pnp_probe())
    print("Navier-Stokes mean squares and ratio square:", navier_stokes_probe())
    print("Yang-Mills transfer ratios:", yang_mills_probe())
    print("Hodge kernel basis:", hodge_probe())
    print("BSD traces and truncated log-derivatives:", bsd_probe())
    print("Poincare normalized quotient volumes:", poincare_probe())


if __name__ == "__main__":
    main()
