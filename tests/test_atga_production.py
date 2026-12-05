import copy
from datetime import timedelta
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from remetheon.research import atga_production as prod
from remetheon.research import atga_execute as ex

SUBJECT = {"commit": "a" * 40, "tree": "b" * 40}
AUDIT = "c" * 64


def stamp(value):
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


class ProductionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        # The assessment resolves both directories strictly; keep evidence outside the subject.
        (self.root / "subject").mkdir()
        self.artifacts = self.root / "evidence"
        self.artifacts.mkdir()
        (self.artifacts / "review.txt").write_text("Synthetic test evidence, never real acceptance.\n")
        self.now = prod.utc_now()
        self.keys = {}
        self.policy = {"schema": "mathos.atga-public-trust/1", "reviewers": {}, "revoked": [],
                       "issued_at": stamp(self.now-timedelta(hours=1)),
                       "expires_at": stamp(self.now+timedelta(days=1))}
        for role in prod.ROLES:
            key = self.root / (role + ".pem")
            self.openssl("genpkey", "-algorithm", "ED25519", "-out", str(key))
            pub = self.openssl("pkey", "-in", str(key), "-pubout", "-outform", "DER")
            self.assertTrue(pub.startswith(prod.SPKI_PREFIX))
            self.keys[role] = key
            self.policy["reviewers"][role] = {"id": "fixture-" + role, "public_key": pub[-32:].hex()}

    def openssl(self, *args):
        return subprocess.run([prod.OPENSSL, *args], check=True, capture_output=True, timeout=10).stdout

    def receipt(self, requirement, audit=AUDIT):
        criteria = (prod.ac.CRITERIA[requirement.split(":", 1)[1]]
                    if requirement.startswith("interface:") else (requirement,))
        statement = {"schema": "mathos.atga-production-review/1", "requirement": requirement,
                     "subject": SUBJECT, "audit_digest": audit, "policy_digest": ex.fingerprint(self.policy),
                     "decision": "accept", "issued_at": stamp(self.now),
                     "expires_at": stamp(self.now+timedelta(hours=1)),
                     "criteria": {k: ["review.txt"] for k in criteria},
                     "artifacts": {"review.txt": ex.sha((self.artifacts / "review.txt").read_bytes())}}
        signatures = {}
        for role in prod.REQUIREMENTS[requirement]:
            path = self.root / "message"
            path.write_bytes(prod.message(statement, role, self.policy["reviewers"][role]["id"]))
            signatures[role] = self.openssl("pkeyutl", "-sign", "-inkey", str(self.keys[role]),
                                            "-rawin", "-in", str(path)).hex()
        return {"statement": statement, "signatures": signatures}

    def verify(self, receipts, digest=None, now=None):
        return prod.verify_receipts(receipts, self.policy, digest or ex.fingerprint(self.policy),
                                    SUBJECT, AUDIT, self.artifacts, now or self.now)

    def test_real_signatures_and_role_separation(self):
        receipt = self.receipt("interface:workspace")
        accepted, rejected = self.verify([receipt])
        self.assertIn("interface:workspace", accepted)
        self.assertEqual(rejected, {})
        receipt["signatures"].pop("security_review")
        self.assertEqual(self.verify([receipt])[1]["interface:workspace"], "missing-role-signature")

    def test_invalid_signature_and_changed_artifact(self):
        receipt = self.receipt("security_review")
        forged = copy.deepcopy(receipt)
        forged["signatures"]["security_review"] = "00" * 64
        self.assertEqual(self.verify([forged])[1]["security_review"], "invalid-signature")
        (self.artifacts / "review.txt").write_text("changed\n")
        self.assertEqual(self.verify([receipt])[1]["security_review"], "artifact-mismatch")

    def test_policy_pin_expiration_and_duplicate_roles(self):
        receipt = self.receipt("security_review")
        with self.assertRaises(ValueError):
            self.verify([receipt], digest="0" * 64)
        self.assertEqual(self.verify([receipt], now=self.now+timedelta(hours=2))[1]["security_review"],
                         "expired-or-not-yet-valid")
        with self.assertRaises(ValueError):
            self.verify([receipt], now=self.now+timedelta(days=2))
        self.policy["reviewers"]["security_review"] = self.policy["reviewers"]["native_acceptance"].copy()
        with self.assertRaises(ValueError):
            self.verify([])

    def test_revocation_and_wrong_audit(self):
        receipt = self.receipt("security_review")
        self.policy["revoked"] = [ex.fingerprint(receipt["statement"])]
        self.assertEqual(self.verify([receipt])[1]["security_review"], "revoked")
        receipt = self.receipt("security_review", "d" * 64)
        self.assertEqual(self.verify([receipt])[1]["security_review"], "scope-or-decision-mismatch")

    def test_missing_evidence_and_prerequisite_block(self):
        audit = {"body": {"subject": SUBJECT, "engineering_open": ["benchmark_summary"]}, "digest": AUDIT}
        with patch.object(prod.ac, "subject", return_value=SUBJECT), patch.object(prod.rel, "audit", return_value=audit):
            empty = prod.assess(self.root)["body"]
            self.assertEqual(len(empty["interface_open"]), 10)
            self.assertEqual(len(empty["external_open"]), 7)
            receipt = self.receipt("interface:notation")
            body = prod.assess(self.root / "subject", policy=self.policy, policy_digest=ex.fingerprint(self.policy),
                               receipts=[receipt], artifacts=self.artifacts)["body"]
            self.assertIn("interface:notation", body["signed_requirements"])
            self.assertIn("notation", body["interface_open"])
            self.assertEqual(body["status"], "blocked")

    def test_all_signed_still_no_deployment(self):
        audit = {"body": {"subject": SUBJECT, "engineering_open": []}, "digest": AUDIT}
        receipts = [self.receipt(k) for k in prod.REQUIREMENTS]
        with patch.object(prod.ac, "subject", return_value=SUBJECT), patch.object(prod.rel, "audit", return_value=audit):
            body = prod.assess(self.root / "subject", policy=self.policy, policy_digest=ex.fingerprint(self.policy),
                               receipts=receipts, artifacts=self.artifacts)["body"]
        self.assertEqual(body["status"], "eligible-for-final-human-decision")
        self.assertEqual(len(body["interface_review_accepted"]), 10)
        self.assertEqual(body["release_disposition"], "HOLD")
        self.assertFalse(body["execution_authorized"])
        self.assertFalse(body["deployment_authorized"])
        self.assertFalse(body["publication_authorized"])


if __name__ == "__main__":
    unittest.main()
