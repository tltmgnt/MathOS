import copy
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from remetheon.research import atga_model_candidates as mc
from remetheon.research import atga_feature_execute as fx
from remetheon.research import atga_synthesis as syn
from remetheon.research import atga_execute as ex

SOURCE = Path(__file__).resolve().parents[1]


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "source"
        # Historical candidate fixture must retain the exact pre-feature implementation.
        files = {p: subprocess.run(["git", "-C", str(SOURCE), "show",
                    "70ed2945a47a79d0eb441f801058d867db210553:" + p],
                    check=True, capture_output=True).stdout for p in fx.DEPENDENCIES}
        ex.stage(self.root, files)
        for args in (("init",), ("config", "user.email", "fixture@example.invalid"),
                     ("config", "user.name", "fixture"), ("add", "."), ("commit", "-m", "fixture")):
            subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)

    def proposals(self, checkout):
        ctx = mc.context(checkout, self.root)
        assets = ctx["body"]["reference_assets"]
        rows = []
        for model, comment in (("fixture-a", "<!-- Longer candidate label -->"),
                               ("fixture-b", "<!-- B -->")):
            new = dict(assets)
            new[mc.ASSETS[0]] += comment + "\n"
            rows.append({"provider": "local", "model": model,
                         "context_sha256": ctx["digest"], "assets": new})
        return ctx, rows


class ModelCandidateTests(Fixture):
    def setUp(self):
        super().setUp()
        mock = patch.object(syn.planner, "plan", return_value={"digest": "a" * 64,
                            "body": {"tasks": [{"gate": "workspace", "status": "review-required"}]}})
        mock.start()
        self.addCleanup(mock.stop)
        self.ctx, self.rows = self.proposals("mock")
        self.request, self.candidates = mc.prepare("mock", self.root, self.rows)

    def test_exact_scope_and_reproducibility(self):
        self.assertEqual(mc.prepare("mock", self.root, self.rows), (self.request, self.candidates))
        _, base = fx.prepare("mock", self.root)
        fixed = [r for r in base["body"]["files"] if r["path"] not in mc.ASSETS]
        for candidate in self.candidates:
            self.assertEqual([r for r in candidate["body"]["files"] if r["path"] not in mc.ASSETS], fixed)
            patch_file = self.root.parent / "candidate.patch"
            patch_file.write_text(candidate["body"]["patch"])
            subprocess.run(["git", "-C", str(self.root), "apply", "--check", str(patch_file)],
                           check=True, capture_output=True)
        self.assertFalse((self.root / "mathos/workspace.py").exists())

    def test_invalid_proposals(self):
        for change in ({"context_sha256": "0" * 64},
                       {"model": "../bad"},
                       {"assets": {"mathos/core.py": "bad\n"}},
                       {"assets": dict(self.ctx["body"]["reference_assets"])},
                       {"assets": {mc.ASSETS[0]: "x" * (mc.MAX_ASSET + 1) + "\n",
                                   mc.ASSETS[1]: "x\n"}}):
            rows = [dict(self.rows[0], **change)]
            with self.subTest(change=list(change)), self.assertRaises(ValueError):
                mc.prepare("mock", self.root, rows)
        with self.assertRaises(ValueError):
            mc.prepare("mock", self.root, [self.rows[0], self.rows[0]])

    def test_no_execution_without_approval(self):
        with patch.object(ex, "invoke") as invoke:
            with self.assertRaises(ValueError):
                mc.execute("mock", self.root, self.rows, self.request, self.request["sha256"])
            with self.assertRaises(ValueError):
                mc.execute("mock", self.root, self.rows, self.request, "0" * 64, allow_run=True)
            invoke.assert_not_called()

    def test_ranking_and_failure_suppression(self):
        with patch.object(ex, "pinned_modules", return_value={}), \
             patch.object(ex, "invoke", return_value=(0, fx.PROBE)), \
             patch.object(fx, "checked_gate", return_value={"status": "passed"}):
            b = mc.execute("mock", self.root, self.rows, self.request, self.request["sha256"], allow_run=True)["body"]
        self.assertEqual(b["selected_index"], 1)
        self.assertEqual(b["candidate"], self.candidates[1])
        self.assertFalse(b["execution_authorized"])
        with patch.object(ex, "pinned_modules", return_value={}), \
             patch.object(ex, "invoke", return_value=(0, fx.PROBE)), \
             patch.object(fx, "checked_gate", return_value={"status": "failed"}) as gate:
            b = mc.execute("mock", self.root, self.rows, self.request, self.request["sha256"], allow_run=True)["body"]
        self.assertEqual(gate.call_count, 2)
        self.assertIsNone(b["selected_index"])
        self.assertNotIn("candidate", b)

    def test_failed_probe_no_gate(self):
        with patch.object(ex, "pinned_modules", return_value={}), \
             patch.object(ex, "invoke", return_value=(1, dict(fx.PROBE, probe_passed=False))), \
             patch.object(fx, "checked_gate") as gate, self.assertRaises(ValueError):
            mc.execute("mock", self.root, self.rows, self.request, self.request["sha256"], allow_run=True)
        gate.assert_not_called()


@unittest.skipUnless(os.environ.get("ATGA_EXECUTION_TRU_CHECKOUT"), "requires pinned sandbox")
class RealModelCandidates(Fixture):
    def test_actual_isolated_comparison(self):
        checkout = os.environ["ATGA_EXECUTION_TRU_CHECKOUT"]
        _, rows = self.proposals(checkout)
        request, candidates = mc.prepare(checkout, self.root, rows)
        body = mc.execute(checkout, self.root, rows, request, request["sha256"], allow_run=True)["body"]
        self.assertEqual(body["selected_index"], 1)
        self.assertEqual(body["candidate"], candidates[1])
        self.assertTrue(all(r["status"] == "fixture-pass" for r in body["attempts"]))
        self.assertEqual(body["verified_gate_count"], 0)
        self.assertFalse((self.root / "mathos/workspace.py").exists())


if __name__ == "__main__":
    unittest.main()
