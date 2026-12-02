import copy
import unittest
from fractions import Fraction as Q

from mathos.research.dynamics_polynomial_oracle import _decode, _mul, _poly, oracle


def system(*components):
    return {"dimension": len(components), "components": list(components)}


def bridge(n, *components):
    return {"domain": n, "codomain": len(components), "components": list(components)}


def check(kind, inputs, native):
    oracle({"kind": kind, "inputs": inputs}, {"native": native})


X = _poly(((1,), 1))
X2 = _poly(((2,), 1))
X3 = _poly(((3,), 1))
U = _poly(((1, 0), 1))
W = _poly(((0, 1), 1))
V = _poly(((2, 0), 1), ((0, 2), 1))


class PolynomialOracleTests(unittest.TestCase):
    def test_exact_rational_cancellation(self):
        p = _decode(_poly(((0,), Q(1, 3)), ((1,), Q(2, 5))), 1)
        q = _decode(_poly(((0,), Q(1, 3)), ((1,), Q(-2, 5))), 1)
        self.assertEqual(_mul(p, q, 1), {(0,): Q(1, 9), (2,): Q(-4, 25)})

    def test_malformed_dimensions_and_duplicate_terms(self):
        for raw in (U, X+X, [[[True], "1", "1"]], [[[1], "0", "1"]],
                    [[[1], "2", "2"]], [[[1], "1", "0"]]):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                _decode(raw, 1)
        with self.assertRaises(ValueError):
            _mul({(1, 0): Q(1)}, {(1,): Q(1)}, 1)
        with self.assertRaises(ValueError):
            check("discrete_invariant", system(X), {"polynomial": U})

    def test_discrete_and_continuous_invariants(self):
        check("discrete_invariant", system(X), {"polynomial": X2})
        check("continuous_invariant", system(W, _poly(((1, 0), -1))), {"polynomial": V})
        with self.assertRaises(ValueError):
            check("continuous_invariant", system(X), {"polynomial": X2})

    def test_dimension_changing_bridge(self):
        f = system(U, W)
        g = system(X)
        inputs = {"target": f, "source": g}
        check("discrete_bridge", inputs, {"bridge": bridge(2, U)})
        with self.assertRaises(ValueError):
            check("discrete_bridge", inputs, {"bridge": bridge(2, X)})
        with self.assertRaises(ValueError):
            check("discrete_bridge", inputs, {"bridge": bridge(2, U, W)})

    def test_closure_seed_coordinates(self):
        inputs = {"system": system(U, W), "seeds": [U, W]}
        native = {"basis": [U, W], "linear_system": system(U, W),
                  "bridge": bridge(2, U, W),
                  "seed_rows": [_poly(((0,), 1)), _poly(((1,), 1))]}
        check("discrete_closure", inputs, native)
        bad = copy.deepcopy(native)
        bad["seed_rows"][1] = _poly(((2,), 1))
        with self.assertRaises(ValueError):
            check("discrete_closure", inputs, bad)
        bad = copy.deepcopy(native)
        bad["bridge"]["components"] = [W, U]
        with self.assertRaises(ValueError):
            check("discrete_closure", inputs, bad)

    def test_nonlinear_energy_and_annihilator(self):
        f = system(_poly(((1, 0), -1), ((0, 2), -1)),
                   _poly(((1, 1), 1), ((0, 1), -1)))
        base = {"polynomial": V, "positivity": [], "decay": [
            {"weight": "2", "polynomial": U}, {"weight": "2", "polynomial": W}]}
        check("lyapunov", {"field": f}, base)
        strict = {"lyapunov": base, "power": 1, "rate": "2", "residual": []}
        check("strict_stability", {"field": f}, strict)
        check("differential_relation", {"field": f, "observable": V},
              {"operator": _poly(((0,), 2), ((1,), 1))})
        with self.assertRaises(ValueError):
            check("strict_stability", {"field": f}, {**strict, "rate": "3"})

    def test_cubic_algebraic_dissipation(self):
        f = system(_poly(((3,), -1)))
        base = {"polynomial": X2, "positivity": [], "decay": [
            {"weight": "2", "polynomial": X2}]}
        strict = {"lyapunov": base, "power": 2, "rate": "2", "residual": []}
        check("strict_stability", {"field": f}, strict)
        with self.assertRaises(ValueError):
            check("strict_stability", {"field": f}, {**strict, "power": 1})

    def test_zero_operator_not_relation(self):
        for op in ([], _poly(((0,), 1))):
            with self.assertRaises(ValueError):
                check("differential_relation", {"field": system([]), "observable": X},
                      {"operator": op})


if __name__ == "__main__":
    unittest.main()
