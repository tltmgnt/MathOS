import copy
import unittest
from unittest.mock import patch

from mathos.research import competitive_gaps as gaps
from mathos.research import release_evidence as release

SHA = "a"*40
MERGE = "b"*40
REPO = {"id": release.REPO_ID, "full_name": release.REPO}


def run(filename, **changes):
    body = {"head_sha": SHA, "head_branch": "main", "event": "workflow_dispatch",
            "repository": REPO, "head_repository": REPO,
            "path": ".github/workflows/" + filename, "id": 1, "run_number": 1,
            "run_attempt": 1, "status": "completed", "conclusion": "success"}
    body.update(changes)
    return body


def github(path):
    if path.startswith("/compare/"):
        before = path.split("/compare/")[1].split("...")[0]
        return {"status": "ahead", "merge_base_commit": {"sha": before}}
    if path.startswith("/pulls/"):
        return {"number": int(path.rsplit("/", 1)[1]), "merged": True, "state": "closed",
                "base": {"ref": "main", "repo": REPO}, "merge_commit_sha": MERGE}
    if path.startswith("/actions/workflows/"):
        filename = path.split("/")[3]
        return {"total_count": 1, "workflow_runs": [run(filename)]}
    raise AssertionError(path)


class ReleaseEvidenceTests(unittest.TestCase):
    def test_complete_scope_closes_only_consolidation(self):
        with patch.object(release, "_get", side_effect=github):
            packet = gaps.analyze(release_sha=SHA)
            self.assertTrue(packet["body"]["release_audit"]["accepted"])
            self.assertEqual(set(packet["body"]["evidence"]), {"consolidation"})
            self.assertIn("distributed", [r["gate"] for r in packet["body"]["frontier"]])
            self.assertTrue(gaps.verify(packet, release_sha=SHA))
        self.assertFalse(gaps.verify(packet))

    def test_branch_ci_cannot_close_release(self):
        def mock(path):
            r = github(path)
            if path.startswith("/actions/workflows/"):
                r["workflow_runs"][0]["event"] = "pull_request"
            return r
        with patch.object(release, "_get", side_effect=mock):
            self.assertFalse(release.audit(SHA)["accepted"])
            self.assertIn("consolidation", gaps.analyze(release_sha=SHA)["body"]["open_gates"])

    def test_open_pr_or_not_in_release(self):
        def mock(path):
            r = github(path)
            if path == "/pulls/452":
                r["merged"] = False
            if path.startswith("/compare/" + MERGE):
                r["status"] = "diverged"
            return r
        with patch.object(release, "_get", side_effect=mock):
            result = release.audit(SHA)
            self.assertFalse(result["accepted"])
            self.assertEqual(result["prs"][1]["status"], "not_verified_merged_into_main")
            self.assertEqual(result["prs"][0]["status"], "not_in_release")

    def test_latest_failure_not_hidden_by_old_success(self):
        def mock(path):
            r = github(path)
            if path.startswith("/actions/workflows/mathlib-theorems.yml/"):
                r["workflow_runs"].append(run("mathlib-theorems.yml", id=2, run_number=2,
                                               conclusion="failure"))
                r["total_count"] = 2
            return r
        with patch.object(release, "_get", side_effect=mock):
            result = release.audit(SHA)
            self.assertFalse(result["accepted"])
            self.assertEqual(result["workflows"][0]["run_id"], 2)

    def test_wrong_commit_fork_or_incomplete_history(self):
        for changes in ({"head_sha": MERGE}, {"head_repository": {"id": 5}},
                        {"path": ".github/workflows/unrelated.yml"}):
            def mock(path):
                r = github(path)
                if path.startswith("/actions/workflows/"):
                    r["workflow_runs"][0].update(changes)
                return r
            with patch.object(release, "_get", side_effect=mock):
                self.assertFalse(release.audit(SHA)["accepted"])
        def incomplete(path):
            r = github(path)
            if path.startswith("/actions/workflows/"):
                r["total_count"] = 101
            return r
        with patch.object(release, "_get", side_effect=incomplete):
            self.assertFalse(release.audit(SHA)["accepted"])

    def test_unavailable_and_bad_sha(self):
        with patch.object(release, "_get", side_effect=release.EvidenceUnavailable):
            self.assertFalse(release.audit(SHA)["accepted"])
        with self.assertRaises(ValueError):
            release.audit("main")

    def test_rehashed_release_claim_rejected(self):
        with patch.object(release, "_get", side_effect=release.EvidenceUnavailable):
            packet = gaps.analyze(release_sha=SHA)
            fake = copy.deepcopy(packet)
            fake["body"]["release_audit"]["accepted"] = True
            from remetheon.memory.theorem_memory import _digest
            fake["digest"] = _digest(fake["body"])
            self.assertFalse(gaps.verify(fake, release_sha=SHA))


if __name__ == "__main__":
    unittest.main()
