import copy
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from remetheon.research import atga_acceptance as ac
from remetheon.research import atga_execute as ex
from remetheon.research import atga_repair as planner
from remetheon.research import interface_gaps as gaps


def git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def simulated_advisory(source, graph, changed):
    from graphlib import TopologicalSorter
    affected = planner.impact(graph, changed)
    order = [k for k in TopologicalSorter(graph).static_order() if k in affected]
    return {"report": {"affected": order}}


class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "source"
        self.root.mkdir()
        git(self.root, "init")
        git(self.root, "config", "user.email", "fixture@example.invalid")
        git(self.root, "config", "user.name", "fixture")
        (self.root / "fixture").write_text("synthetic subject\n")
        for path in {row[2] for row in gaps.GATES.values()}:
            file = self.root / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("synthetic gate source\n")
        git(self.root, "add", ".")
        git(self.root, "commit", "-m", "fixture")
        self.subject = ac.subject(self.root)
        self.artifacts = Path(tmp.name) / "artifacts"
        self.artifacts.mkdir()
        (self.artifacts / "review.txt").write_text("synthetic review evidence\n")
        self.trust = {"schema": "mathos.atga-trust/1", "reviewers": {
            "technical": {"id": "fixture-tech", "key": "11" * 32},
            "independent": {"id": "fixture-review", "key": "22" * 32}}, "revoked": []}
        checkout = os.environ.get("ATGA_TRU_CHECKOUT")
        self.checkout = checkout or "mock"
        if not checkout:
            for mock in (patch.object(planner, "pinned_source", return_value=b"fixture"),
                         patch.object(planner, "tru_analyze", side_effect=simulated_advisory)):
                mock.start()
                self.addCleanup(mock.stop)

    def receipt(self, gate):
        statement = {"schema": "mathos.atga-review/1", "subject": self.subject,
                     "gate": gate, "decision": "accept",
                     "criteria": {k: ["review.txt"] for k in ac.CRITERIA[gate]},
                     "artifacts": {"review.txt": ex.sha((self.artifacts / "review.txt").read_bytes())}}
        signatures = {role: ac.mac(statement, role, row["id"], bytes.fromhex(row["key"]))
                      for role, row in self.trust["reviewers"].items()}
        return {"statement": statement, "signatures": signatures}

    def plan(self, receipts, **kwargs):
        return ac.replan(self.checkout, self.root, self.artifacts, receipts, self.trust, **kwargs)

    def test_empty_and_next_frontier(self):
        body = self.plan([])["body"]
        self.assertEqual(set(body["frontier"]), {"workspace", "privacy"})
        receipts = [self.receipt("workspace")]
        packet = self.plan(receipts)
        body = packet["body"]
        self.assertEqual(body["review_accepted_gate_count"], 1)
        self.assertEqual(set(body["frontier"]), {"notation", "voice", "privacy"})
        self.assertEqual(body["independently_measured_gate_count"], 0)
        self.assertTrue(ac.verify(self.checkout, self.root, self.artifacts, receipts, self.trust, packet))
        forged = copy.deepcopy(packet)
        forged["body"]["review_accepted_gate_count"] = 10
        forged["digest"] = ex.fingerprint(forged["body"])
        self.assertFalse(ac.verify(self.checkout, self.root, self.artifacts, receipts, self.trust, forged))

    def test_dependency_and_revocation(self):
        workspace, notation = self.receipt("workspace"), self.receipt("notation")
        body = self.plan([notation])["body"]
        self.assertIn("notation", body["blocked_reviews"])
        self.assertEqual(body["review_accepted_gate_count"], 0)
        self.assertEqual(self.plan([notation, workspace])["body"]["review_accepted_gate_count"], 2)
        self.trust["revoked"] = [ex.fingerprint(workspace["statement"])]
        body = self.plan([workspace, notation])["body"]
        self.assertEqual(body["review_accepted_gate_count"], 0)
        self.assertIn("notation", body["blocked_reviews"])
        self.assertIn("workspace", body["frontier"])

    def test_tampered_receipt_and_artifacts(self):
        receipt = self.receipt("workspace")
        forged = copy.deepcopy(receipt)
        forged["signatures"]["technical"] = "0" * 64
        with self.assertRaises(ValueError):
            self.plan([forged])
        with self.assertRaises(ValueError):
            self.plan([receipt, receipt])
        (self.artifacts / "review.txt").write_text("changed")
        with self.assertRaises(ValueError):
            self.plan([receipt])

    def test_dirty_and_stale_release(self):
        receipt = self.receipt("workspace")
        (self.root / "fixture").write_text("changed")
        with self.assertRaises(ValueError):
            self.plan([receipt])
        git(self.root, "add", ".")
        git(self.root, "commit", "-m", "next release")
        with self.assertRaises(ValueError):
            self.plan([receipt])

    def test_duplicate_reviewer_keys(self):
        self.trust["reviewers"]["independent"]["key"] = self.trust["reviewers"]["technical"]["key"]
        with self.assertRaises(ValueError):
            self.plan([])

    def test_full_synthetic_review_does_not_authorize_release(self):
        body = self.plan([self.receipt(gate) for gate in gaps.GATES])["body"]
        self.assertEqual(body["review_accepted_gate_count"], len(gaps.GATES))
        self.assertEqual(body["open_gates"], [])
        self.assertEqual(body["tasks"], [])
        self.assertEqual(body["status"], "modeled-target-reviewed")
        self.assertEqual(body["release_disposition"], "HOLD")
        self.assertFalse(body["execution_authorized"])


if __name__ == "__main__":
    unittest.main()
