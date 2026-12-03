import copy
import json
import os
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import INIT_PROFILE, TheoremMemory
from remetheon.memory.universal_ir import obligation
from mathos.research import domain_router
from mathos.research.evidence_contracts import (
    claim, evidence, replay, validate_claim, validate_evidence, validate_result,
    recheck_result, _result, _seal,
)

SHA = "a"*40
TRUE = {"nodes":[{"op":"const","name":"True"}],"root":0}
FALSE = {"nodes":[{"op":"const","name":"False"}],"root":0}
INTRO = {"nodes":[{"op":"const","name":"True.intro"}],"root":0}


class EvidenceContractsTests(unittest.TestCase):
    def _theorem(self):
        m=TheoremMemory(":memory:")
        try:
            rid=m.admit(TRUE,{"kind":"term","term":INTRO})
            c=claim("theorem",{"profile":INIT_PROFILE,"graph":TRUE},source_sha=SHA)
            e=evidence(c,rid)
            self.assertEqual(replay(c,e,work_cap=1000,check_cap=1)["result"]["status"],
                             "unavailable")
            self.assertEqual(replay(c,e,memory=m,work_cap=1000,check_cap=0)
                             ["result"]["status"],"deferred")
            r=replay(c,e,memory=m,work_cap=1000,check_cap=1)["result"]
            self.assertEqual(r["status"],"proved")
            self.assertEqual(r["assurance"],"kernel_checked")
            c,e,r=json.loads(json.dumps([c,e,r]))
            self.assertEqual(validate_result(c,e,r),r)
            self.assertTrue(recheck_result(c,e,r,memory=m,work_cap=1000,check_cap=1)
                            ["matches_previous"])
            wrong=claim("theorem",{"profile":INIT_PROFILE,"graph":FALSE},source_sha=SHA)
            wrong_e=evidence(wrong,rid)
            self.assertEqual(replay(wrong,wrong_e,memory=m,work_cap=1000,check_cap=1)
                             ["result"]["status"],"rejected")
            # A self-consistent hash is not authentication or a proof.
            forged=_result(wrong,wrong_e,"proved","kernel_checked",wrong["target_id"])
            validate_result(wrong,wrong_e,forged)
            self.assertFalse(recheck_result(wrong,wrong_e,forged,memory=m,
                                             work_cap=1000,check_cap=1)["fresh_positive"])
            m.quarantine(rid,"withdraw theorem")
            fresh=recheck_result(c,e,r,memory=m,work_cap=1000,check_cap=1)
            self.assertFalse(fresh["fresh_positive"])
            self.assertFalse(fresh["matches_previous"])
        finally:
            m.close()

    def test_simulated_theorem_contract(self):
        with patch("remetheon.memory.general_theorem.check",
                   side_effect=lambda g,**kw:{**obligation(g),"status":"kernel_checked"}):
            self._theorem()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_actual_theorem_contract(self):
        self._theorem()

    def test_domain_and_binding(self):
        body=domain_router.request("prime.count",{"n":10})
        c=claim("domain",body,source_sha=SHA)
        e=evidence(c,domain_router.compute(body))
        self.assertEqual(replay(c,e,work_cap=1000,check_cap=0)["result"]["status"],"deferred")
        r=replay(c,e,work_cap=1000,check_cap=1)["result"]
        self.assertEqual(r["status"],"resolved")
        self.assertEqual(r["observation"],4)
        self.assertEqual(r["assurance"],"domain_replayed_not_kernel")
        self.assertTrue(recheck_result(c,e,r,work_cap=1000,check_cap=1)["matches_previous"])
        self.assertEqual(replay(c,evidence(c,{}),work_cap=1000,check_cap=1)
                         ["result"]["status"],"rejected")
        for item,key,value,validator in [
            (c,"version","mathos-claim/v2",lambda x:validate_claim(x)),
            (e,"claim","0"*64,lambda x:validate_evidence(c,x)),
            (r,"assurance","kernel_checked",lambda x:validate_result(c,e,x)),
        ]:
            broken=copy.deepcopy(item)
            broken[key]=value
            with self.assertRaises(ValueError):
                validator(broken)
            # Even resealed incompatible versions and bindings must fail.
            with self.assertRaises(ValueError):
                validator(_seal({k:v for k,v in broken.items() if k!="id"}))
        with self.assertRaises(ValueError):
            evidence(c,{"invalid":1.5})
        wrong=claim("domain",domain_router.request("prime.count",{"n":11}),source_sha=SHA)
        with self.assertRaises(ValueError):
            validate_evidence(wrong,e)
        with patch("mathos.research.domain_router.verify",return_value={
                "obligation":c["target_id"],"assurance":"domain_replayed_not_kernel",
                "resolved":False,"observation":"inconclusive"}):
            result=replay(c,e,work_cap=1000,check_cap=1)["result"]
            self.assertEqual(result["status"],"inconclusive")
            self.assertFalse(recheck_result(c,e,result,work_cap=1000,check_cap=1)["fresh_positive"])


if __name__=="__main__":
    unittest.main()
