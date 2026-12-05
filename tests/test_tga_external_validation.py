import json
import unittest
from unittest.mock import patch
from tools import tga_external_validation as v


class ExternalValidationTests(unittest.TestCase):
    def test_frozen_manifest_disjoint(self):
        m=json.loads(v.MANIFEST.read_text())
        old=v.external.manifest()["cases"]
        self.assertEqual(len(m["cases"]),32)
        self.assertEqual(len({r["blob"] for r in m["cases"]}),32)
        self.assertFalse({r["blob"] for r in m["cases"]}&{r["blob"] for r in old})
        self.assertFalse({r["path"] for r in m["cases"]}&{r["path"] for r in old})
        self.assertEqual(m["revision"],v.REVISION)

    def test_selection_independent_of_order(self):
        rows=[{"group":g,"blob":f"{g}-{i:02d}","path":f"{g}/{i}.cnf","size":i}
              for g in v.GROUPS for i in range(10)]
        old=[r for r in rows if r["size"]==0]
        chosen,counts=v.select(rows,old)
        self.assertEqual(counts,{g:9 for g in v.GROUPS})
        self.assertEqual(chosen,v.select(list(reversed(rows)),old)[0])
        self.assertEqual({r["size"] for r in chosen},set(range(1,9)))
        with self.assertRaisesRegex(ValueError,"insufficient"):
            v.select(rows[:8],old)

    def test_known_malformed_input_retained_without_solver_credit(self):
        raw=b"p cnf 2 2\n1 0\n-1 2\n"
        source={"group":"dubois","path":"fixture.cnf","expected":"unsat",
                "blob":v.external.blob_sha(raw),"size":len(raw)}
        reason="missing header, clause terminator or clause count mismatch"
        with self.assertRaisesRegex(ValueError,"unexpected strict DIMACS rejection"):
            v.decode_case(source,raw)
        with patch.dict(v.KNOWN_REJECTED,{source["path"]:(source["blob"],reason)},clear=True):
            decoded=v.decode_case(source,raw)
            self.assertEqual(decoded["status"],"INPUT_REJECTED")
            with patch.object(v.b,"candidate",side_effect=AssertionError("no solver")), \
                 patch.object(v.b,"comparator",side_effect=AssertionError("no solver")), \
                 patch.object(v.p,"portfolio",side_effect=AssertionError("no solver")):
                row=v.rejected_record(source,decoded)
            self.assertFalse(row["solver_executed"])
            self.assertNotIn("candidate",row)
            summary=v.summarize([row])["dubois"]
            self.assertEqual((summary["cases"],summary["evaluable"],summary["input_rejected"]),(1,0,1))
            self.assertEqual(summary["portfolio_verified"],0)
            self.assertEqual(summary["portfolio_unknown"],0)
            with self.assertRaisesRegex(ValueError,"pinned source byte mismatch"):
                v.decode_case(source,raw+b"0")

    def test_real_certificate_paths(self):
        for group,cnf in (("aim_sat",[[1]]),("aim_unsat",[[1],[-1]])):
            row={"group":group,"path":"fixture","expected":v.expected(group),"blob":"fixture"}
            result=v.evaluate(row,1,cnf,"fixture")
            self.assertTrue(result["candidate"]["verified"])
            self.assertTrue(result["glucose4"]["verified"])
            self.assertTrue(result["portfolio"]["final"]["verified"])


if __name__=="__main__":
    unittest.main()
