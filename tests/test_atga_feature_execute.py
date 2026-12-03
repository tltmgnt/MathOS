import copy
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from remetheon.research import atga_feature_execute as feature
from remetheon.research import atga_execute as ex
from remetheon.research import atga_synthesis as syn

SOURCE = Path(__file__).resolve().parents[1]


class FeatureFixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "source"
        # Historical candidate fixture must retain the exact pre-feature implementation.
        files = {p: subprocess.run(["git", "-C", str(SOURCE), "show",
                    "70ed2945a47a79d0eb441f801058d867db210553:" + p],
                    check=True, capture_output=True).stdout for p in feature.DEPENDENCIES}
        # Reconstruct a synthetic pre-feature fixture, not the installed workspace.
        ex.stage(self.root, files)
        for args in (("init",), ("config", "user.email", "fixture@example.invalid"),
                     ("config", "user.name", "fixture"), ("add", "."), ("commit", "-m", "fixture")):
            subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)
        self.original = {p: (self.root / p).read_bytes() for p in feature.DEPENDENCIES}

    def unchanged(self):
        self.assertEqual({p: (self.root / p).read_bytes() for p in feature.DEPENDENCIES}, self.original)
        self.assertFalse((self.root / "mathos/workspace.py").exists())


class FeatureExecutionTests(FeatureFixture):
    def setUp(self):
        super().setUp()
        mock = patch.object(syn.planner, "plan", return_value={"digest": "a" * 64,
                             "body": {"tasks": [{"gate": "workspace", "status": "review-required"}]}})
        mock.start()
        self.addCleanup(mock.stop)
        self.request, self.candidate = feature.prepare("mock", self.root)

    def test_approval_binds_source_and_gates(self):
        with patch.object(ex, "invoke") as invoke:
            with self.assertRaises(ValueError):
                feature.execute("mock", self.root, self.request, self.request["sha256"])
            forged = copy.deepcopy(self.request)
            forged["campaign"]["gate_scripts"][feature.GATES["security"]] = "0" * 64
            forged["sha256"] = ex.fingerprint(forged["campaign"])
            with self.assertRaises(ValueError):
                feature.execute("mock", self.root, forged, forged["sha256"], allow_run=True)
            invoke.assert_not_called()
        self.unchanged()

    def test_baseline_and_candidate_snapshots(self):
        before, after = feature.snapshots(self.root, self.request["campaign"], self.candidate)
        self.assertNotIn("mathos/workspace.py", before)
        self.assertEqual(set(after) - set(before), set(syn.FILES))
        for name in feature.SCRIPTS:
            self.assertEqual(before[name], after[name])
        self.assertNotEqual(before[syn.WEB], after[syn.WEB])
        self.unchanged()

    def simulated(self, outcome, probe=True):
        calls = []
        def run(modules, script, args, timeout):
            calls.append(script)
            if script == "isolation.py":
                return (0, feature.PROBE) if probe else (1, dict(feature.PROBE, probe_passed=False))
            root, name, expected = args
            self.assertNotEqual(root, self.root)
            self.assertEqual(modules["feature_runner.py"], feature.RUNNER.encode())
            self.assertEqual((root / "mathos/workspace.py").exists(), expected == 0)
            if name == feature.GATES["security"] and not outcome:
                return 0, {"status": "failed", "exit_code": 1, "expected_exit_code": 0}
            return 0, {"status": "passed", "exit_code": expected, "expected_exit_code": expected}
        with patch.object(ex, "pinned_modules", return_value={}), patch.object(ex, "invoke", side_effect=run):
            if not probe:
                with self.assertRaises(ValueError):
                    feature.execute("mock", self.root, self.request, self.request["sha256"], allow_run=True)
                self.assertEqual(calls, ["isolation.py"])
                return None
            result = feature.execute("mock", self.root, self.request, self.request["sha256"], allow_run=True)
        self.unchanged()
        return result["body"], calls

    def test_all_four_gates_and_failed_gate_blocks(self):
        body, calls = self.simulated(True)
        self.assertEqual(len(calls), 5)
        self.assertEqual(body["candidate"], self.candidate)
        self.assertEqual(body["verified_gate_count"], 0)
        self.assertFalse(body["source_mutation_authorized"])
        body, calls = self.simulated(False)
        self.assertEqual(len(calls), 4)
        self.assertEqual(body["results"]["independent-check"], {"status": "blocked"})
        self.assertNotIn("candidate", body)

    def test_failed_probe_no_candidate_execution(self):
        self.simulated(False, probe=False)
        self.unchanged()

    def test_stale_source_rejected(self):
        (self.root / syn.WEB).write_text("changed")
        with patch.object(ex, "invoke") as invoke, self.assertRaises(ValueError):
            feature.execute("mock", self.root, self.request, self.request["sha256"], allow_run=True)
        invoke.assert_not_called()


@unittest.skipUnless(os.environ.get("ATGA_EXECUTION_TRU_CHECKOUT"),
                     "requires pinned TopoRepair and accepted sandbox")
class RealFeatureExecutionTests(FeatureFixture):
    def test_actual_isolated_workspace_candidate(self):
        checkout = os.environ["ATGA_EXECUTION_TRU_CHECKOUT"]
        request, candidate = feature.prepare(checkout, self.root)
        result = feature.execute(checkout, self.root, request, request["sha256"], allow_run=True)
        self.assertEqual(result["body"]["status"], "candidate-review-required")
        self.assertEqual(result["body"]["candidate"], candidate)
        self.assertEqual(set(result["body"]["results"]), set(ex.STEPS))
        self.assertTrue(all(v["status"] == "passed" for v in result["body"]["results"].values()))
        self.assertEqual(result["body"]["release_disposition"], "HOLD")
        self.unchanged()


if __name__ == "__main__":
    unittest.main()
