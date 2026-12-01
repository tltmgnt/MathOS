"""Cross-check native elimination arithmetic, not the kernel or persistence."""
import itertools
import unittest
from fractions import Fraction as Q

from mathos.research import polynomial_conservation as d
from mathos.research import continuous_invariants as c
from mathos.research import differential_relations as r
from mathos.research import dynamics_polynomial_oracle as o
from mathos.research.operator_algebra import _decode


def search(reducer, components, n, steps):
    rows, found = [], []
    m = (0,)*(n-1)+(1,)
    for _ in range(steps):
        row, relation = reducer(m, components, rows, n)
        if row is None:
            found.append(relation)
        else:
            rows.append(row)
            rows.sort(key=lambda a: tuple(a["pivot"]), reverse=True)
        m = d._next(m)
    return found


def relation(field, observable, steps):
    rows = []
    image = dict(observable)
    for k in range(steps):
        row, operator = r._reduce(image, k, rows, len(field))
        if row is None:
            return operator
        rows.append(row)
        rows.sort(key=lambda a: tuple(a["pivot"]), reverse=True)
        image = r._advance(image, field, len(field))
    return None


def replay_operator(field, observable, operator):
    coefficients = o._decode(operator, 1)
    current = dict(observable)
    terms = []
    for k in range(max(coefficients)[0]+1):
        terms.append(o._scale(current, coefficients.get((k,), Q(0))))
        current = o._lie(current, field)
    return o._sum(terms)


class NativeDynamicsArithmeticTests(unittest.TestCase):
    def test_graded_monomial_enumeration(self):
        for n in (1, 2, 3, 4):
            expected = sorted((m for m in itertools.product(range(5), repeat=n)
                               if 1 <= sum(m) <= 4), key=lambda m: (sum(m), m))
            m = (0,)*(n-1)+(1,)
            actual = []
            for _ in expected:
                actual.append(m)
                m = d._next(m)
            self.assertEqual(actual, expected)

    def test_discrete_reflection_shear(self):
        maps = [{(1, 0): Q(1), (0, 1): Q(1)}, {(0, 1): Q(-1)}]
        found = search(d._reduce, maps, 2, 14)
        self.assertIn(o._poly(((1, 0), 2), ((0, 1), 1)), found)
        for raw in found:
            p = o._decode(raw, 2)
            self.assertEqual(o._compose(p, maps, 2), p)

    def test_nonlinear_discrete_shear(self):
        maps = [{(1, 0): Q(1)}, {(0, 1): Q(1), (2, 0): Q(1)}]
        found = search(d._reduce, maps, 2, 14)
        self.assertIn(o._poly(((1, 0), 1)), found)
        for raw in found:
            p = o._decode(raw, 2)
            self.assertEqual(o._compose(p, maps, 2), p)

    def test_rational_oscillator_invariant(self):
        field = [{(0, 1): Q(1, 2)}, {(1, 0): Q(-2)}]
        found = search(c._reduce, field, 2, 14)
        self.assertIn(o._poly(((2, 0), 4), ((0, 2), 1)), found)
        for raw in found:
            self.assertEqual(o._lie(o._decode(raw, 2), field), {})

    def test_second_order_differential_relation(self):
        field = [{(0, 1): Q(1)}, {(1, 0): Q(-1)}]
        seed = {(1, 0): Q(1)}
        self.assertIsNone(relation(field, seed, 2))
        operator = relation(field, seed, 3)
        self.assertEqual(operator, o._poly(((0,), 1), ((2,), 1)))
        self.assertEqual(replay_operator(field, seed, operator), {})

    def test_nonlinear_energy_relation(self):
        field = [{(1, 0): Q(-1), (0, 2): Q(-1)},
                 {(1, 1): Q(1), (0, 1): Q(-1)}]
        seed = {(2, 0): Q(1), (0, 2): Q(1)}
        operator = relation(field, seed, 2)
        self.assertEqual(operator, o._poly(((0,), 2), ((1,), 1)))
        self.assertEqual(replay_operator(field, seed, operator), {})

    def test_nilpotent_derivative_relation(self):
        field = [{(0,): Q(1)}]
        seed = {(2,): Q(1)}
        self.assertIsNone(relation(field, seed, 3))
        operator = relation(field, seed, 4)
        self.assertEqual(operator, o._poly(((3,), 1)))
        self.assertEqual(replay_operator(field, seed, operator), {})

    def test_growing_derivatives_bounded_prefix(self):
        field = [{(2,): Q(1)}]
        seed = {(1,): Q(1)}
        self.assertIsNone(relation(field, seed, 8))
        for k in range(8):
            self.assertEqual(r._advance(seed, field, 1), o._lie(seed, field))
            seed = r._advance(seed, field, 1)


if __name__ == "__main__":
    unittest.main()
