import copy
from pathlib import Path
import tempfile
import subprocess
import unittest
from unittest.mock import patch

from mathos.research import atga_cycle as cycle
from mathos.research import atga_acceptance as ac
from mathos.research import atga_execute as ex
from mathos.research import atga_repair as planner

PATH = "mathos/web.py"


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True).stdout


class CycleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "source"
        self.root.mkdir()
        git(self.root, "init")
        git(self.root, "config", "user.email", "fixture@example.invalid")
        git(self.root, "config", "user.name", "fixture")
        self.files = {PATH: b"VALUE = 1\n",
                      "regression.py": b"raise SystemExit(42)\n",
                      "security.py": b"raise SystemExit(0)\n",
                      "independent.py": b"raise SystemExit(0)\n"}
        for name, data in self.files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        git(self.root, "add", ".")
        git(self.root, "commit", "-m", "baseline")
        self.subject = ac.subject(self.root)
        self.fresh = self.planning("workspace", {})
        self.campaign = self.job(self.fresh, "workspace")

    def planning(self, gate, accepted):
        body = {"subject": ac.subject(self.root), "target": "unified",
                "accepted_reviews": accepted, "open_gates": [gate],
                "tasks": [{"gate": gate, "source": PATH, "status": "review-required"}]}
        return {"body": body, "digest": ex.fingerprint(body)}

    def job(self, planning, gate):
        return {"schema": "mathos.atga-campaign/1", "planning_digest": planning["digest"],
                "gate": gate, "files": {k: ex.sha(v) for k, v in self.files.items()},
                "target": PATH, "old": self.files[PATH].decode().strip(),
                "replacements": ["VALUE = 2" if gate == "workspace" else "VALUE = 3"],
                "gates": {"regression": "regression.py", "security": "security.py",
                          "independent-check": "independent.py"}}

    def execute_fake(self, checkout, source, job, approved, fresh):
        self.assertNotEqual(Path(source), self.root)
        self.assertEqual(ex.snapshot(source, job["files"]), self.files)
        return {"body": {"selected_index": 0}}

    def step(self, fresh, job, **kwargs):
        with patch.object(ac, "replan", return_value=fresh), \
             patch.object(ex, "_execute_planned", side_effect=self.execute_fake):
            return cycle.step("mock", self.root, "mock", [], {}, job,
                              ex.fingerprint(job), allow_run=True, **kwargs)

    def successor(self, text="VALUE = 2\n", extra=False):
        self.files[PATH] = text.encode()
        (self.root / PATH).write_bytes(self.files[PATH])
        if extra:
            (self.root / "unrelated").write_text("unrelated\n")
        git(self.root, "add", ".")
        git(self.root, "commit", "-m", "successor")

    def test_reviewed_successor_unlocks_next_round(self):
        prior = self.step(self.fresh, self.campaign)
        self.assertEqual(prior["body"]["accepted_before"], [])
        self.assertEqual((self.root / PATH).read_bytes(), b"VALUE = 1\n")
        self.successor()
        fresh = self.planning("notation", {"workspace": "receipt"})
        job = self.job(fresh, "notation")
        nxt = self.step(fresh, job, previous=prior, previous_digest=prior["digest"])
        self.assertEqual(nxt["body"]["accepted_before"], ["workspace"])
        self.assertEqual(nxt["body"]["previous_digest"], prior["digest"])
        self.assertEqual(nxt["body"]["gate"], "notation")
        self.assertEqual((self.root / PATH).read_bytes(), b"VALUE = 2\n")
        self.assertFalse(nxt["body"]["execution_authorized"])

    def test_reject_missing_review_and_forged_checkpoint(self):
        prior = self.step(self.fresh, self.campaign)
        self.successor()
        fresh = self.planning("notation", {})
        with self.assertRaises(ValueError):
            cycle.assert_transition(prior, prior["digest"], self.root, fresh)
        fresh = self.planning("notation", {"workspace": "receipt"})
        forged = copy.deepcopy(prior)
        forged["body"]["candidate"]["sha256"] = "0" * 64
        forged["digest"] = ex.fingerprint(forged["body"])
        with self.assertRaises(ValueError):
            cycle.assert_transition(forged, prior["digest"], self.root, fresh)

    def test_reject_unrelated_successor_change(self):
        prior = self.step(self.fresh, self.campaign)
        self.successor(extra=True)
        fresh = self.planning("notation", {"workspace": "receipt"})
        with self.assertRaises(ValueError):
            cycle.assert_transition(prior, prior["digest"], self.root, fresh)

    def test_reject_wrong_candidate_bytes(self):
        prior = self.step(self.fresh, self.campaign)
        self.successor("VALUE = 9\n")
        fresh = self.planning("notation", {"workspace": "receipt"})
        with self.assertRaises(ValueError):
            cycle.assert_transition(prior, prior["digest"], self.root, fresh)

    def test_reject_stale_campaign_before_execution(self):
        stale = copy.deepcopy(self.campaign)
        stale["planning_digest"] = "0" * 64
        with self.assertRaises(ValueError):
            self.step(self.fresh, stale)

    def test_manifest_must_match_committed_blobs(self):
        self.files[PATH] = b"VALUE = 9\n"
        (self.root / PATH).write_bytes(self.files[PATH])
        files = {k: ex.sha(v) for k, v in self.files.items()}
        with self.assertRaises(ValueError):
            cycle.clean_snapshot(self.root, files, self.subject)

    def test_bounded_run_and_stop(self):
        row = {"source": self.root, "receipts": [], "campaign": self.campaign,
               "approved": ex.fingerprint(self.campaign)}
        with self.assertRaises(ValueError):
            cycle.run("mock", "mock", {}, [row] * 4, allow_run=True)
        failed = {"body": {"candidate": None}, "digest": "a" * 64}
        with patch.object(cycle, "step", return_value=failed) as step:
            body = cycle.run("mock", "mock", {}, [row, row], allow_run=True)["body"]
        self.assertEqual(step.call_count, 1)
        self.assertEqual(body["executed_rounds"], 1)
        self.assertEqual(body["status"], "no-passing-candidate")


if __name__ == "__main__":
    unittest.main()
