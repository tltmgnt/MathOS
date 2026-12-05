"""Exact bounded probes for the 2026-12-04 Millennium daily report."""
from fractions import Fraction
from itertools import product
from math import log, sqrt, tanh
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from remetheonx.autonomy import prove


def det(a):
    a = [list(map(Fraction, row)) for row in a]
    out = Fraction(1)
    for i in range(len(a)):
        k = next(k for k in range(i, len(a)) if a[k][i])
        if k != i:
            a[i], a[k] = a[k], a[i]
            out = -out
        p = a[i][i]
        out *= p
        for j in range(i + 1, len(a)):
            q = a[j][i] / p
            for l in range(i, len(a)):
                a[j][l] -= q * a[i][l]
    return out


def rh():
    # Spectrum +/-1, +/-2, +/-3i/4; even moments are exact rationals.
    eta = Fraction(3, 4)
    def moment(k):
        if k % 2:
            return Fraction(0)
        return 2 + 2 * (2 ** k) + 2 * ((-1) ** (k // 2)) * eta ** k
    ds = [det([[moment(i + j) for j in range(d + 1)] for i in range(d + 1)]) for d in range(5)]
    assert all(x > 0 for x in ds[:3]) and ds[3] < 0
    return ds


def pnp():
    problem = {
        "id": "odd-complement-parity",
        "axioms": [{"variables": [f"x{i}", f"y{i}"], "rhs": 1} for i in range(5)],
        "conclusion": {"variables": [f"{c}{i}" for c in "xy" for i in range(5)], "rhs": 1},
    }
    result = prove(problem)
    assert result["status"] == "PROVED_FINITE_XOR_ENTAILMENT" and result["proof_checked"]
    for x in product((0, 1), repeat=5):
        y = tuple(1 - b for b in x)
        assert all((x[i] ^ x[j]) == (y[i] ^ y[j]) for i in range(5) for j in range(i + 1, 5))
        assert (sum(x) & 1) != (sum(y) & 1)
    return result


def navier_stokes():
    # Exact averages of the projected field listed in the report.
    projected = Fraction(9, 25) * Fraction(1, 4) + Fraction(1, 4) + Fraction(36, 25) * Fraction(1, 4)
    assert projected == Fraction(7, 10)
    return projected, projected / 2


def yang_mills():
    values = [(L, tanh(log(L))) for L in (2, 4, 8, 16, 32, 64)]
    assert all(abs(r - (L * L - 1) / (L * L + 1)) < 1e-15 for L, r in values)
    assert values[-1][1] > values[0][1] and values[-1][1] > .99
    return values


def hodge():
    pairs = [(i, j) for i in range(4) for j in range(i + 1, 4)]
    triples = [(i, j, k) for i in range(4) for j in range(i + 1, 4) for k in range(j + 1, 4)]
    matrix = [[int(set(p).issubset(t)) for p in pairs] for t in triples]
    minor = det([row[:4] for row in matrix])
    kernel = ([0, 1, -1, -1, 1, 0], [1, 0, -1, -1, 0, 1])
    assert minor == -2
    assert all(all(sum(row[j] * v[j] for j in range(6)) == 0 for row in matrix) for v in kernel)
    return matrix, minor, kernel


def bsd():
    def bound(P):
        return (4 * log(P) + 8) / sqrt(P)
    values = [(P, bound(P)) for P in (47, 10**3, 10**6)]
    assert values[0][1] > 1 and values[-1][1] < .1
    return values


def poincare():
    # Scalar spectrum on S^3: l(l+2)/R^2; a quotient keeps only invariant modes.
    spectrum = [l * (l + 2) for l in range(1, 8)]
    assert spectrum[0] == 3 and all(x >= 3 for x in spectrum)
    return spectrum


if __name__ == "__main__":
    print("RH determinants:", rh())
    print("PNP XOR certificate:", pnp())
    print("NS projected mean-square and ratio-square:", navier_stokes())
    print("YM local transfer ratios:", yang_mills())
    print("Hodge matrix/minor/kernel:", hodge())
    print("BSD Hasse-only tail bounds:", bsd())
    print("Poincare covering spectrum:", poincare())
    print("PASS: seven bounded probes")
