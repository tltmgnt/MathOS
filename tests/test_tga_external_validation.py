import json
import unittest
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

    def test_real_certificate_paths(self):
        for group,cnf in (("aim_sat",[[1]]),("aim_unsat",[[1],[-1]])):
            row={"group":group,"path":"fixture","expected":v.expected(group),"blob":"fixture"}
            result=v.evaluate(row,1,cnf,"fixture")
            self.assertTrue(result["candidate"]["verified"])
            self.assertTrue(result["glucose4"]["verified"])
            self.assertTrue(result["portfolio"]["final"]["verified"])


if __name__=="__main__":
    unittest.main()
