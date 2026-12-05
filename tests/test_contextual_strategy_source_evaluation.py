import json
import os
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import _digest
from remetheon.memory.universal_ir import obligation
from scripts.contextual_strategy_source_evaluation import CASES, UPSTREAM, provenance, run


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class SourceEvaluationTests(unittest.TestCase):
    def _check(self, report):
        self.assertEqual(report["manifest_id"], _digest(report["manifest"]))
        self.assertEqual(report["upstream_commit"], UPSTREAM)
        self.assertEqual(tuple(r["case"] for r in report["manifest"]), CASES)
        self.assertEqual(report["summary"]["chosen"], report["policy"]["chosen"])
        self.assertEqual(report["summary"]["generalization_certification"], "NOT_CERTIFIED")
        for item in report["manifest"]:
            self.assertEqual(item["sources"], provenance(item["case"]))
            self.assertTrue(all(UPSTREAM in s["url"] for s in item["sources"]))
        cases = {r["case"]: r for r in report["evaluation_runs"]}
        for name in ("and_imp_left", "and_imp", "nat_add_identities"):
            self.assertTrue(all(a["verified_success"] for a in cases[name]["runs"]), name)
        # A known theorem is unresolved in this fragment, not refuted.
        self.assertFalse(any(a["verified_success"] for a in cases["or_comm_forward"]["runs"]))
        arithmetic = cases["nat_add_identities"]["runs"]
        self.assertEqual([a["direct_selected_records"] for a in arithmetic], [3, 2, 2])

    def test_simulated_source_manifest_and_scope(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._check(run())

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_source_evaluation(self):
        report = run()
        self._check(report)
        print("CONTEXTUAL_SOURCE_EVALUATION " + json.dumps({
            "manifest": report["manifest"], "manifest_id": report["manifest_id"],
            "policy": report["policy"], "summary": report["summary"],
            "runs": [{"case": r["case"], "runs": [{k: a[k] for k in (
                "arm", "verified_success", "checker_calls", "charged_work_units",
                "direct_selected_records", "elapsed_seconds")} for a in r["runs"]]}
                for r in report["evaluation_runs"]]}, sort_keys=True), flush=True)


if __name__ == "__main__":
    unittest.main()
