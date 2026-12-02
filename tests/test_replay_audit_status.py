import unittest

from mathos.research.replay_audit_status import audit_failure


class ReplayAuditStatusTests(unittest.TestCase):
    def test_only_expected_success(self):
        for expected in ("structural_only", "kernel_checked"):
            self.assertIsNone(audit_failure({"status": expected}, expected))
        self.assertEqual(audit_failure({"status": "structural_only"}, "kernel_checked")["status"],
                         "replay_unconfirmed")
        self.assertEqual(audit_failure({"status": "kernel_checked"}, "structural_only")["status"],
                         "replay_unconfirmed")

    def test_budget_denial_remains_retryable(self):
        row = {"status": "deferred", "reason": "resource_limit"}
        for expected in ("structural_only", "kernel_checked"):
            self.assertEqual(audit_failure(row, expected),
                             {"status": "deferred", "reason": "resource_limit", "audit": row})

    def test_integrity_blocks_both_gates(self):
        for status in ("structural_error", "index_inconsistent", "quarantine_blocked"):
            for expected in ("structural_only", "kernel_checked"):
                result = audit_failure({"status": status}, expected)
                self.assertEqual(result["status"], "rejected")
                self.assertEqual(result["reason"], "audit_" + status)

    def test_unknown_and_checker_failures_are_unconfirmed(self):
        for status in ("replay_error", "replay_unconfirmed", "unexpected", None):
            result = audit_failure({"status": status}, "kernel_checked")
            self.assertEqual(result["status"], "replay_unconfirmed")
        with self.assertRaises(ValueError):
            audit_failure({}, "accepted")
        with self.assertRaises(ValueError):
            audit_failure(None, "kernel_checked")


if __name__ == "__main__":
    unittest.main()
