import io
import unittest

from mathos.research.proof_regression_receipts import REQUIRED, ReceiptResult, receipt


class ProofRegressionReceiptTests(unittest.TestCase):
    def execute(self, method, *, count=1, required=None):
        fixture = type("Fixture", (unittest.TestCase,), {"test_proof": method})
        test = fixture("test_proof")
        result = unittest.TextTestRunner(stream=io.StringIO(), resultclass=ReceiptResult).run(
            unittest.TestSuite(fixture("test_proof") for _ in range(count)))
        return receipt(result, [test.id()] if required is None else required)

    def test_real_success_required(self):
        report = self.execute(lambda self: None)
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["tests_run"], 1)
        self.assertEqual(report["required_not_passed"], [])

    def test_skipped_required_fails(self):
        report = self.execute(lambda self: self.skipTest("kernel unavailable"))
        self.assertEqual(report["status"], "incomplete_or_failed")
        self.assertEqual(report["required_not_passed"], report["required"])
        self.assertEqual(report["skips"][0]["reason"], "kernel unavailable")

    def test_missing_empty_and_duplicate_fail(self):
        for count, required in ((1, ["missing"]), (0, None), (2, None)):
            self.assertEqual(self.execute(lambda self: None, count=count, required=required)["status"],
                             "incomplete_or_failed")

    def test_failures_errors_expected_failure(self):
        def error(self):
            raise RuntimeError("checker crashed")
        for method, key in ((lambda self: self.fail("bad proof"), "failures"),
                            (error, "errors"),
                            (unittest.expectedFailure(lambda self: self.fail("known bug")), "expected_failures"),
                            (unittest.expectedFailure(lambda self: None), "unexpected_successes")):
            report = self.execute(method)
            self.assertEqual(report["status"], "incomplete_or_failed")
            self.assertTrue(report[key])

    def test_subtest_failure_blocks_receipt(self):
        def subtest(self):
            with self.subTest(case=1):
                self.fail("incorrect certificate")
        self.assertEqual(self.execute(subtest)["status"], "incomplete_or_failed")

    def test_fixed_kernel_roster(self):
        self.assertEqual(len(REQUIRED), 11)
        self.assertEqual(sum(map(len, REQUIRED.values())), 13)
        self.assertTrue(all(len(names) == len(set(names)) for names in REQUIRED.values()))


if __name__ == "__main__":
    unittest.main()
