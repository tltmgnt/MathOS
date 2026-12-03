import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from remetheon.research import atga_execute as ex
from remetheon.research import atga_repair as planner

PROBE = {"backend": "bubblewrap-required", "probe_passed": True,
         "probe_status": "passed", "execution_authorized": False}
TARGET = "mathos/web.py"
FILES = {
    TARGET: b"VALUE = 1\n",
    "regression.py": b"from pathlib import Path\nimport sys\nvalue = Path('mathos/web.py').read_text()\nsys.exit(0 if value == 'VALUE = 2\\n' else 42)\n",
    "security.py": b"from pathlib import Path\nassert Path('mathos/web.py').read_text() == 'VALUE = 2\\n'\n",
    "independent.py": b"import ast\nfrom pathlib import Path\nassert ast.parse(Path('mathos/web.py').read_text()).body[0].value.value == 2\n",
}
PLANNING = {"digest": "a" * 64, "body": {"tasks": [
    {"gate": "workspace", "source": TARGET, "status": "review-required"},
    {"gate": "notation", "source": TARGET, "status": "blocked"}]}}


def campaign(planning):
    return {"schema": "mathos.atga-campaign/1", "planning_digest": planning["digest"],
            "gate": "workspace", "files": {k: ex.sha(v) for k, v in FILES.items()},
            "target": TARGET, "old": "VALUE = 1",
            "replacements": ["VALUE = 3", "VALUE = 2"],
            "gates": {"regression": "regression.py", "security": "security.py",
                      "independent-check": "independent.py"}}


def simulated_response(modules, script, args, timeout):
    if script == "isolation.py":
        return 0, PROBE
    plan = ex.read_json(args[1])
    assert args[-2:] == ["--allow-run", "--require-isolation"]
    assert ex.snapshot(args[0], plan["files"]) == FILES
    success = plan["new"] == "VALUE = 2"
    data, diff = ex.candidate_patch(FILES[TARGET], plan["old"], plan["new"], TARGET)
    rows = {}
    for i, step in enumerate(ex.STEPS):
        expected = 42 if i == 0 else 0
        rows[step] = {"status": "passed", "exit_code": expected, "expected_exit_code": expected}
    if not success:
        rows["regression"] = {"status": "failed", "exit_code": 42, "expected_exit_code": 0}
        rows["security"] = rows["independent-check"] = {"status": "blocked"}
    body = {"schema": 3, "plan_sha256": ex.fingerprint(plan),
            "results": rows, "status": "candidate-review-required" if success else "failed",
            "execution_authorized": False, "execution_mode": "bubblewrap-required"}
    if success:
        body.update(patch=diff, patch_sha256=ex.sha(diff.encode()), candidate_sha256=ex.sha(data))
    return (0 if success else 1), {"report": body, "sha256": ex.fingerprint(body)}


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "source"
        ex.stage(self.root, FILES)
        self.job = campaign(PLANNING)
        self.approved = ex.fingerprint(self.job)

    def test_approval_and_frontier(self):
        with self.assertRaises(ValueError):
            ex.execute("missing", self.root, self.job, self.approved)
        with self.assertRaises(ValueError):
            ex.validate_campaign(self.job, "0" * 64, PLANNING)
        job = dict(self.job, gate="notation")
        with self.assertRaises(ValueError):
            ex.validate_campaign(job, ex.fingerprint(job), PLANNING)
        job = dict(self.job, replacements=["a", "b", "c", "d", "e"])
        with self.assertRaises(ValueError):
            ex.validate_campaign(job, ex.fingerprint(job), PLANNING)

    def test_stale_source_and_path_rejected(self):
        (self.root / TARGET).write_text("VALUE = 9\n")
        with self.assertRaises(ValueError):
            ex.snapshot(self.root, self.job["files"])
        with self.assertRaises(ValueError):
            ex.read_source(self.root, "../escape")
        with self.assertRaises(ValueError):
            ex.candidate_patch(b"aaa\n", "aa", "b", TARGET)

    def run_simulated(self, runner):
        with patch.object(planner, "plan", return_value=PLANNING), \
             patch.object(ex, "pinned_modules", return_value={}), \
             patch.object(ex, "invoke", side_effect=runner):
            return ex.execute("mock", self.root, self.job, self.approved, allow_run=True)

    def test_first_success_and_no_checkout_mutation(self):
        body = self.run_simulated(simulated_response)["body"]
        self.assertEqual(body["selected_index"], 1)
        self.assertEqual(len(body["attempts"]), 2)
        self.assertEqual(body["verified_gate_count"], 0)
        self.assertFalse(body["source_mutation_authorized"])
        self.assertEqual(ex.snapshot(self.root, self.job["files"]), FILES)

    def test_probe_fails_closed(self):
        calls = []
        def runner(modules, script, args, timeout):
            calls.append(script)
            return 1, dict(PROBE, probe_passed=False)
        with self.assertRaises(ValueError):
            self.run_simulated(runner)
        self.assertEqual(calls, ["isolation.py"])

    def test_rehashed_wrong_patch_rejected(self):
        def runner(*args):
            code, packet = simulated_response(*args)
            if args[1] == "repair.py" and code == 0:
                packet["report"]["patch"] = "forged"
                packet["sha256"] = ex.fingerprint(packet["report"])
            return code, packet
        with self.assertRaises(ValueError):
            self.run_simulated(runner)

    def test_all_fail_no_patch(self):
        self.job["replacements"] = ["VALUE = 3"]
        self.approved = ex.fingerprint(self.job)
        body = self.run_simulated(simulated_response)["body"]
        self.assertIsNone(body["selected_index"])
        self.assertEqual(body["status"], "no-passing-candidate")
        self.assertNotIn("patch", body["attempts"][0]["evidence"]["report"])


@unittest.skipUnless(os.environ.get("ATGA_EXECUTION_TRU_CHECKOUT"),
                     "requires pinned checkout and accepted unprivileged Linux sandbox")
class RealSandboxTest(unittest.TestCase):
    def test_two_candidates_in_real_isolation(self):
        checkout = os.environ["ATGA_EXECUTION_TRU_CHECKOUT"]
        planning = planner.plan(checkout)
        job = campaign(planning)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "synthetic"
            ex.stage(root, FILES)
            body = ex.execute(checkout, root, job, ex.fingerprint(job),
                              allow_run=True)["body"]
            self.assertEqual(body["selected_index"], 1)
            self.assertEqual(len(body["attempts"]), 2)
            self.assertEqual(ex.snapshot(root, job["files"]), FILES)
            self.assertEqual(body["release_disposition"], "HOLD")


if __name__ == "__main__":
    unittest.main()
