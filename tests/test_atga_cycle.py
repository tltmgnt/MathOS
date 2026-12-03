import copy
import os
from pathlib import Path
import tempfile
import subprocess
import unittest
from unittest.mock import patch

from remetheon.research import atga_cycle as cycle
from remetheon.research import atga_acceptance as ac
from remetheon.research import atga_execute as ex
from remetheon.research import atga_repair as planner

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


@unittest.skipUnless(os.environ.get("ATGA_EXECUTION_TRU_CHECKOUT"),
                     "requires pinned checkout and accepted sandbox")
class RealCycleTests(unittest.TestCase):
    def test_two_review_bound_rounds(self):
        checkout = os.environ["ATGA_EXECUTION_TRU_CHECKOUT"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            root.mkdir()
            artifacts = Path(tmp) / "artifacts"
            artifacts.mkdir()
            evidence = artifacts / "review.txt"
            evidence.write_text("synthetic fixture review, not real interface evidence\n")
            trust = {"schema": "mathos.atga-trust/1", "reviewers": {
                "technical": {"id": "fixture-tech", "key": "11" * 32},
                "independent": {"id": "fixture-review", "key": "22" * 32}}, "revoked": []}
            git(root, "init")
            git(root, "config", "user.email", "fixture@example.invalid")
            git(root, "config", "user.name", "fixture")
            (root / "mathos").mkdir()
            (root / PATH).write_text("VALUE = 1\n")
            for n in (2, 3):
                (root / f"regression{n}.py").write_text(
                    "from pathlib import Path\nimport sys\n"
                    + f"sys.exit(0 if Path({PATH!r}).read_text() == {('VALUE = ' + str(n) + chr(10))!r} else 42)\n")
                (root / f"security{n}.py").write_text(
                    "from pathlib import Path\n"
                    + f"assert Path({PATH!r}).read_text() == {('VALUE = ' + str(n) + chr(10))!r}\n")
                (root / f"independent{n}.py").write_text(
                    "import ast\nfrom pathlib import Path\n"
                    + f"assert ast.parse(Path({PATH!r}).read_text()).body[0].value.value == {n}\n")
            git(root, "add", ".")
            git(root, "commit", "-m", "baseline")
            def job(gate, n, receipts):
                planning = ac.replan(checkout, root, artifacts, receipts, trust)
                gates = {"regression": f"regression{n}.py", "security": f"security{n}.py",
                         "independent-check": f"independent{n}.py"}
                return {"schema": "mathos.atga-campaign/1", "planning_digest": planning["digest"],
                        "gate": gate, "target": PATH,
                        "files": {p: ex.sha((root / p).read_bytes()) for p in [PATH, *gates.values()]},
                        "old": f"VALUE = {n-1}", "replacements": [f"VALUE = {n}"], "gates": gates}
            first = job("workspace", 2, [])
            prior = cycle.step(checkout, root, artifacts, [], trust, first, ex.fingerprint(first), allow_run=True)
            self.assertEqual(prior["body"]["candidate"]["sha256"], ex.sha(b"VALUE = 2\n"))
            self.assertEqual((root / PATH).read_bytes(), b"VALUE = 1\n")
            # This fixture explicitly models a human-reviewed external application and commit.
            (root / PATH).write_text("VALUE = 2\n")
            git(root, "add", PATH)
            git(root, "commit", "-m", "reviewed synthetic candidate")
            statement = {"schema": "mathos.atga-review/1", "subject": ac.subject(root),
                         "gate": "workspace", "decision": "accept",
                         "criteria": {k: ["review.txt"] for k in ac.CRITERIA["workspace"]},
                         "artifacts": {"review.txt": ex.sha(evidence.read_bytes())}}
            receipts = [{"statement": statement, "signatures": {
                role: ac.mac(statement, role, row["id"], bytes.fromhex(row["key"]))
                for role, row in trust["reviewers"].items()}}]
            second = job("notation", 3, receipts)
            nxt = cycle.step(checkout, root, artifacts, receipts, trust, second, ex.fingerprint(second),
                             previous=prior, previous_digest=prior["digest"], allow_run=True)
            self.assertEqual(nxt["body"]["candidate"]["sha256"], ex.sha(b"VALUE = 3\n"))
            self.assertEqual(nxt["body"]["accepted_before"], ["workspace"])
            self.assertEqual((root / PATH).read_bytes(), b"VALUE = 2\n")
            self.assertEqual(nxt["body"]["release_disposition"], "HOLD")


if __name__ == "__main__":
    unittest.main()
