import copy
import os
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from remetheon.memory.theorem_memory import TheoremMemory
from mathos.research.operator_algebra import _encode
from mathos.research.polynomial_conservation import polynomial_map
from mathos.research.continuous_invariants import (
    ContinuousInvariantResearch, candidate, lie_derivative, prove, vector_field, verify,
)


def poly(*terms):
    return _encode({tuple(a): Fraction(v) for a, v in terms})


OSC = vector_field(2, [poly(((0,1),1)), poly(((1,0),-1))])
ENERGY = poly(((2,0),1), ((0,2),1))
NONLINEAR = vector_field(2, [poly(((0,0),1)), poly(((2,0),3))])
SHEAR_INTEGRAL = poly(((3,0),1), ((0,1),-1))


class ContinuousInvariantTests(unittest.TestCase):
    def test_exact_derivative_and_binding(self):
        self.assertEqual(lie_derivative(OSC, ENERGY), [])
        self.assertEqual(lie_derivative(OSC, poly(((1,0),1))), poly(((0,1),1)))
        self.assertEqual(lie_derivative(NONLINEAR, SHEAR_INTEGRAL), [])
        self.assertEqual(lie_derivative(OSC, poly(((0,0),3))), [])
        self.assertEqual(lie_derivative(OSC, []), [])
        item = candidate(OSC, ENERGY)
        self.assertEqual(verify(OSC, item, work_cap=10000)["status"], "invariant_checked")
        self.assertEqual(verify(OSC, item, work_cap=0)["status"], "deferred")
        bad = copy.deepcopy(item)
        bad["polynomial"] = poly(((2,0),1), ((0,2),2))
        self.assertEqual(verify(OSC, bad, work_cap=10000)["status"], "rejected")
        self.assertEqual(verify(NONLINEAR, item, work_cap=10000)["status"], "rejected")
        bad = copy.deepcopy(item)
        bad["version"] = "polynomial-first-integral/v1"
        self.assertEqual(verify(OSC, bad, work_cap=10000)["status"], "rejected")
        with self.assertRaises(ValueError):
            candidate(OSC, poly(((0,0),1)))
        with self.assertRaises(ValueError):
            candidate(OSC, [])
        with self.assertRaises(ValueError):
            candidate(polynomial_map(2, OSC["components"]), ENERGY)

    def test_restart_and_oscillator(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"memory.sqlite"
            m = TheoremMemory(path)
            try:
                r = ContinuousInvariantResearch(m, OSC)
                before = r.snapshot()
                self.assertEqual(r.step(work_cap=0)["status"], "deferred")
                self.assertEqual(r.snapshot(), before)
                for _ in range(3):
                    self.assertEqual(r.step(work_cap=10000)["status"], "progress")
                before = r.snapshot()
            finally:
                m.close()
            m = TheoremMemory(path)
            try:
                r = ContinuousInvariantResearch(m, OSC)
                self.assertEqual(r.snapshot(), before)
                self.assertEqual(r.step(work_cap=10000)["status"], "progress")
                result = r.step(work_cap=10000)
                self.assertEqual(result["status"], "candidate")
                self.assertEqual(result["candidate"]["polynomial"], ENERGY)
                self.assertEqual(list(r.candidates()), [result["candidate"]])
                self.assertEqual(verify(OSC, result["candidate"], work_cap=10000)["status"],
                                 "invariant_checked")
            finally:
                m.close()

    def test_nonlinear_rational_and_negative_controls(self):
        m = TheoremMemory(":memory:")
        try:
            for field, expected, steps in [
                (NONLINEAR, SHEAR_INTEGRAL, 9),
                (vector_field(2, [poly(((0,1),Fraction(1,2))), poly(((1,0),-2))]),
                 poly(((2,0),4), ((0,2),1)), 5),
            ]:
                r = ContinuousInvariantResearch(m, field)
                for _ in range(steps):
                    result = r.step(work_cap=10000)
                self.assertEqual(result["status"], "candidate")
                self.assertEqual(result["candidate"]["polynomial"], expected)
                self.assertEqual(verify(field, result["candidate"], work_cap=10000)["status"],
                                 "invariant_checked")
            drift = vector_field(1, [poly(((0,),1))])
            r = ContinuousInvariantResearch(m, drift)
            for _ in range(6):
                self.assertEqual(r.step(work_cap=10000)["status"], "progress")
            self.assertEqual(list(r.candidates()), [])
            zero = vector_field(1, [[]])
            r = ContinuousInvariantResearch(m, zero)
            self.assertEqual(r.step(work_cap=10000)["candidate"]["polynomial"], poly(((1,),1)))
        finally:
            m.close()

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"), "requires pinned Mathlib")
    def test_actual_ring_replay(self):
        m = TheoremMemory(":memory:", mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        try:
            item = candidate(NONLINEAR, SHEAR_INTEGRAL)
            self.assertEqual(prove(m, NONLINEAR, item, work_cap=100000, check_cap=0)["status"],
                             "deferred")
            result = prove(m, NONLINEAR, item, work_cap=100000, check_cap=20)
            self.assertEqual(result["status"], "kernel_checked", result)
            m.quarantine(result["proof"], "withdrawn")
            self.assertNotEqual(prove(m, NONLINEAR, item, work_cap=100000, check_cap=20)["status"],
                                "kernel_checked")
        finally:
            m.close()


if __name__ == "__main__":
    unittest.main()
