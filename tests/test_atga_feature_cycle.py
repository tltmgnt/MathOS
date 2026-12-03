import copy
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from remetheon.research import atga_acceptance as ac
from remetheon.research import atga_execute as ex
from remetheon.research import atga_feature_cycle as fc
from remetheon.research import atga_feature_execute as fx
from remetheon.research import atga_model_candidates as mc
from remetheon.research import atga_repair as planner
from remetheon.research import atga_synthesis as syn

SOURCE = Path(__file__).resolve().parents[1]


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True).stdout


def passing_rows():
    return {k: {"status": "passed", "exit_code": 42 if i == 0 else 0,
                "expected_exit_code": 42 if i == 0 else 0}
            for i, k in enumerate(ex.STEPS)}


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name) / "baseline"
        self.successor = Path(tmp.name) / "successor"
        self.artifacts = Path(tmp.name) / "artifacts"
        self.artifacts.mkdir()
        (self.artifacts / "review.txt").write_text("Synthetic fixture review only.\n")
        # Historical candidate fixture must retain the exact pre-feature implementation.
        files = {p: subprocess.run(["git", "-C", str(SOURCE), "show",
                    "70ed2945a47a79d0eb441f801058d867db210553:" + p],
                    check=True, capture_output=True).stdout for p in fx.DEPENDENCIES}
        files.update({"regression.py": b"raise SystemExit(42)\n",
                      "security.py": b"raise SystemExit(0)\n",
                      "independent.py": b"raise SystemExit(0)\n"})
        ex.stage(self.base, files)
        git(self.base, "init")
        git(self.base, "config", "user.email", "fixture@example.invalid")
        git(self.base, "config", "user.name", "fixture")
        git(self.base, "add", ".")
        git(self.base, "commit", "-m", "baseline")
        subprocess.run(["git", "clone", "--quiet", str(self.base), str(self.successor)],
                       check=True, capture_output=True)
        git(self.successor, "config", "user.email", "fixture@example.invalid")
        git(self.successor, "config", "user.name", "fixture")
        self.trust = {"schema": "mathos.atga-trust/1", "reviewers": {
            "technical": {"id": "fixture-tech", "key": "11" * 32},
            "independent": {"id": "fixture-review", "key": "22" * 32}}, "revoked": []}

    def apply_fixture(self, candidate, *, extra=False, wrong=False, executable=False):
        for row in candidate["body"]["files"]:
            path = self.successor / row["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(row["content"].encode())
        if extra:
            (self.successor / "unrelated").write_text("unexpected\n")
        if wrong:
            (self.successor / "mathos/workspace.py").write_text("wrong\n")
        if executable:
            (self.successor / "mathos/workspace.py").chmod(0o755)
        git(self.successor, "add", ".")
        if executable:
            git(self.successor, "update-index", "--chmod=+x", "mathos/workspace.py")
        git(self.successor, "commit", "-m", "synthetic reviewed candidate")

    def receipt(self):
        statement = {"schema": "mathos.atga-review/1", "subject": ac.subject(self.successor),
                     "gate": "workspace", "decision": "accept",
                     "criteria": {k: ["review.txt"] for k in ac.CRITERIA["workspace"]},
                     "artifacts": {"review.txt": ex.sha((self.artifacts / "review.txt").read_bytes())}}
        return {"statement": statement, "signatures": {
            role: ac.mac(statement, role, row["id"], bytes.fromhex(row["key"]))
            for role, row in self.trust["reviewers"].items()}}


class FeatureCycleTests(Fixture):
    def setUp(self):
        super().setUp()
        mocked = patch.object(planner, "plan", return_value={"digest": "a" * 64,
                              "body": {"tasks": [{"gate": "workspace", "status": "review-required"}]}})
        mocked.start()
        self.addCleanup(mocked.stop)
        self.request, self.candidate = fx.prepare("mock", self.base)
        campaign = self.request["campaign"]
        body = {"schema": "mathos.atga-feature-execution/1", "subject": campaign["subject"],
                "campaign_sha256": self.request["sha256"], "candidate_digest": self.candidate["digest"],
                "gate": "workspace", "tru_commit": planner.TRU_COMMIT, "module_pins": ex.PINS,
                "gate_scripts": campaign["gate_scripts"], "runner_sha256": campaign["runner_sha256"],
                "probe": fx.PROBE, "results": passing_rows(), "status": "candidate-review-required",
                "verified_gate_count": 0, "release_disposition": "HOLD", "execution_authorized": False,
                "source_mutation_authorized": False, "candidate": self.candidate}
        self.previous = {"body": body, "digest": ex.fingerprint(body)}

    def inputs(self, receipts):
        return ("mock", self.base, self.successor, self.artifacts, receipts, self.trust,
                self.previous, self.previous["digest"], self.request, self.request["sha256"])

    def fake_replan(self, checkout, source, artifacts, receipts, trust, **kwargs):
        accepted, _ = ac.accepted_reviews(ac.subject(source), artifacts, receipts, trust)
        body = {"subject": ac.subject(source), "accepted_reviews": accepted,
                "frontier": ["notation", "voice", "privacy"], "open_gates": ["notation", "voice", "privacy"],
                "tasks": [{"gate": "notation", "source": syn.WEB, "status": "review-required"}]}
        return {"body": body, "digest": ex.fingerprint(body)}

    def test_successor_and_fresh_review_required(self):
        self.apply_fixture(self.candidate)
        with patch.object(ac, "replan", side_effect=self.fake_replan):
            with self.assertRaises(ValueError):
                fc.handoff(*self.inputs([]))
            receipt = self.receipt()
            packet = fc.handoff(*self.inputs([receipt]))
            self.assertIn("notation", packet["body"]["frontier"])
            self.assertFalse(packet["body"]["execution_authorized"])
            self.trust["revoked"] = [ex.fingerprint(receipt["statement"])]
            with self.assertRaises(ValueError):
                fc.handoff(*self.inputs([receipt]))
        self.assertFalse((self.base / "mathos/workspace.py").exists())

    def test_extra_path_rejected(self):
        self.apply_fixture(self.candidate, extra=True)
        with self.assertRaises(ValueError):
            fc.verify_successor(self.base, self.successor, self.candidate)

    def test_wrong_bytes_rejected(self):
        self.apply_fixture(self.candidate, wrong=True)
        with self.assertRaises(ValueError):
            fc.verify_successor(self.base, self.successor, self.candidate)

    def test_mode_change_rejected(self):
        self.apply_fixture(self.candidate, executable=True)
        with self.assertRaises(ValueError):
            fc.verify_successor(self.base, self.successor, self.candidate)

    def test_forged_or_failed_report_rejected(self):
        forged = copy.deepcopy(self.previous)
        forged["body"]["results"]["security"]["status"] = "failed"
        forged["digest"] = ex.fingerprint(forged["body"])
        for digest in (self.previous["digest"], forged["digest"]):
            with self.assertRaises(ValueError):
                fc.reproduce("mock", self.base, forged, digest, self.request, self.request["sha256"])

    def test_model_comparison_selection_reproduced(self):
        ctx = mc.context("mock", self.base)
        assets = ctx["body"]["reference_assets"]
        submissions = []
        for i, comment in enumerate(("<!-- long comment -->", "<!-- x -->")):
            revised = dict(assets)
            revised[mc.ASSETS[0]] += comment + "\n"
            submissions.append({"provider": "local", "model": "fixture-" + str(i),
                                "context_sha256": ctx["digest"], "assets": revised})
        request, candidates = mc.prepare("mock", self.base, submissions)
        body = {"schema": "mathos.atga-model-comparison/1", "subject": ac.subject(self.base),
                "gate": "workspace", "status": "candidate-review-required", "execution_authorized": False,
                "source_mutation_authorized": False, "verified_gate_count": 0, "release_disposition": "HOLD",
                "tru_commit": planner.TRU_COMMIT, "module_pins": ex.PINS, "probe": fx.PROBE,
                "campaign_sha256": request["sha256"], "selected_index": 1, "candidate": candidates[1],
                "attempts": [{**r, "status": "fixture-pass", "results": passing_rows()}
                             for r in request["campaign"]["proposals"]]}
        packet = {"body": body, "digest": ex.fingerprint(body)}
        self.assertEqual(fc.reproduce("mock", self.base, packet, packet["digest"], request,
                                      request["sha256"], submissions), candidates[1])
        body["selected_index"] = 0
        body["candidate"] = candidates[0]
        packet["digest"] = ex.fingerprint(body)
        with self.assertRaises(ValueError):
            fc.reproduce("mock", self.base, packet, packet["digest"], request, request["sha256"], submissions)

    def test_continuation_checks_approval_and_replan(self):
        self.apply_fixture(self.candidate)
        inputs = self.inputs([self.receipt()])
        with patch.object(ac, "replan", side_effect=self.fake_replan):
            handoff = fc.handoff(*inputs)
            plan = handoff["body"]["replan"]
            names = [syn.WEB, "regression.py", "security.py", "independent.py"]
            campaign = {"schema": "mathos.atga-campaign/1", "planning_digest": plan["digest"],
                        "gate": "notation", "target": syn.WEB, "old": syn.LINK, "replacements": [syn.ANCHOR],
                        "files": {k: ex.sha((self.successor / k).read_bytes()) for k in names},
                        "gates": {"regression": "regression.py", "security": "security.py",
                                  "independent-check": "independent.py"}}
            approved = ex.fingerprint(campaign)
            result = {"body": {"replan_digest": plan["digest"], "status": "candidate-review-required"}}
            with patch.object(fc.cycle, "step", return_value=result) as step:
                with self.assertRaises(ValueError):
                    fc.continue_round(*inputs, campaign, approved, "0" * 64, allow_run=True)
                step.assert_not_called()
                packet = fc.continue_round(*inputs, campaign, approved, handoff["digest"], allow_run=True)
                self.assertEqual(packet["body"]["round"], result)
                step.assert_called_once()


@unittest.skipUnless(os.environ.get("ATGA_EXECUTION_TRU_CHECKOUT"), "requires pinned sandbox")
class RealFeatureCycle(Fixture):
    def test_isolated_feature_to_real_replan(self):
        checkout = os.environ["ATGA_EXECUTION_TRU_CHECKOUT"]
        request, candidate = fx.prepare(checkout, self.base)
        report = fx.execute(checkout, self.base, request, request["sha256"], allow_run=True)
        self.assertEqual(report["body"]["status"], "candidate-review-required")
        # Synthetic fixture models an external human-reviewed application.
        self.apply_fixture(candidate)
        packet = fc.handoff(checkout, self.base, self.successor, self.artifacts,
                            [self.receipt()], self.trust, report, report["digest"],
                            request, request["sha256"])
        self.assertEqual(set(packet["body"]["frontier"]), {"notation", "voice", "privacy"})
        self.assertEqual(packet["body"]["replan"]["body"]["review_accepted_gate_count"], 1)
        self.assertEqual(packet["body"]["replan"]["body"]["independently_measured_gate_count"], 0)
        self.assertEqual(packet["body"]["release_disposition"], "HOLD")
        self.assertFalse((self.base / "mathos/workspace.py").exists())


if __name__ == "__main__":
    unittest.main()
