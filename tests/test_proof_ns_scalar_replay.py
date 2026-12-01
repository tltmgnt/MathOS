import unittest

from mathos.research.ns_certificate_lean import example, render
from mathos.research.navier_stokes_continuation import small_data


class ScalarReplayTests(unittest.TestCase):
    def test_binding_and_rejection(self):
        args = example()
        cert = small_data(*args)
        self.assertIn("((1 : ℝ) / 1250)", render(*args, cert))
        cert["bound"]["initial_norm_bound"] = ["0", "1"]
        with self.assertRaises(ValueError):
            render(*args, cert)
        invalid = (*args[:-1], "1/36")
        with self.assertRaises(ValueError):
            render(*invalid, small_data(*invalid))

    def test_kernel_binding_when_mathlib_available(self):
        import copy
        import os
        from mathos.research.ns_certificate_lean import bind, verify_binding
        root = os.environ.get("MATHOS_MATHLIB_ROOT")
        if not root:
            self.skipTest("requires pinned Mathlib")
        args = example()
        record = bind(args, small_data(*args), root)
        verify_binding(record, root)
        self.assertIn("initial_bound", record["theorems"]["tail"]["declaration"])
        self.assertIn("scalar_conditions", record["theorems"]["tail"]["requires"])
        for field in ("declaration", "requires", "transitive_axioms"):
            bad = copy.deepcopy(record)
            bad["theorems"]["tail"][field] = None
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_binding(bad, root)
