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
