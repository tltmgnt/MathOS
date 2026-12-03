import copy
import unittest
from remetheon.workspace_evidence import evidence, digest

PROOF = {"problem":"2x+5=13","steps":[
    {"rule":"subtract","operand":"5","equation":"2x=8"},
    {"rule":"divide","operand":"2","equation":"x=4"}]}


class EvidenceTests(unittest.TestCase):
    def test_exact_replay(self):
        created=evidence({"action":"create","proof":PROOF})
        self.assertEqual(created,evidence({"action":"replay","packet":created["packet"]}))
        self.assertEqual(created["result"]["status"],"verified-complete")
        self.assertEqual(created["provenance"],"unattested")
        self.assertEqual(created["release_disposition"],"HOLD")

    def test_tampering_and_rehashed_false_claim_rejected(self):
        packet=evidence({"action":"create","proof":PROOF})["packet"]
        modified=copy.deepcopy(packet)
        modified["body"]["proof"]["steps"][0]["equation"]="2x=9"
        with self.assertRaises(ValueError):
            evidence({"action":"replay","packet":modified})
        modified["digest"]=digest(modified["body"])
        with self.assertRaises(ValueError):
            evidence({"action":"replay","packet":modified})

    def test_invalid_proof_is_not_certified(self):
        proof=copy.deepcopy(PROOF)
        proof["steps"][0]["equation"]="2x=9"
        row=evidence({"action":"create","proof":proof})
        self.assertEqual(row["result"]["status"],"invalid")
        self.assertEqual(row["result"]["first_unverified_step"],1)
        self.assertEqual(row["integrity"],"consistent")
        self.assertEqual(row["provenance"],"unattested")
        self.assertEqual(row,evidence({"action":"replay","packet":row["packet"]}))

    def test_scope_and_size(self):
        for payload in ({"action":"read-file","path":"/tmp/private"},
                        {"action":"replay","packet":{"body":{},"digest":"0"*64}},
                        {"action":"create","proof":{"problem":"x"*9000,"steps":[]}}):
            with self.assertRaises(ValueError):
                evidence(payload)


if __name__=="__main__":
    unittest.main()
