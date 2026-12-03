import unittest
from tools import tga_family_comparison as f


class FamilyComparisonTests(unittest.TestCase):
    def test_pair_product(self):
        g={x:f.Claim(x,"open") for x in "abcd"}
        g.update(p=f.derived(("a",),("b",)),q=f.derived(("c",),("d",)),t=f.derived(("p","q")))
        row=f.evaluate("fixture","test",g,"t",False)
        self.assertEqual(row["oracle"]["completions"],[["a","c"],["a","d"],["b","c"],["b","d"]])
        self.assertEqual(row["oracle"]["blockers"],[["a","b"],["c","d"]])
        self.assertTrue(row["candidate"]["verified"] and row["sat_reference"]["verified"])

    def test_zero_leaf_cycles_and_external(self):
        g={"a":f.derived(("b",)),"b":f.derived(("a",))}
        self.assertEqual(f.bit_oracle(g,"a")["blockers"],[[]])
        row=f.evaluate("cycle","test",g,"a",True)
        self.assertEqual(row["sat_reference"]["completions"],[])
        g["e"]=f.Claim("e","established_external")
        g["b"]=f.derived(("a",),("e",))
        row=f.evaluate("grounded","test",g,"a",True)
        self.assertEqual(row["sat_reference"]["completions"],[[]])
        self.assertEqual(row["sat_reference"]["blockers"],[])

    def test_reference_budget(self):
        g={"a":f.Claim("a","open")}
        with self.assertRaises(f.ReferenceLimit):
            f.sat_enumerate(g,"a",max_queries=1)

    def test_fixture_inventory(self):
        rows=list(f.fixtures())
        self.assertEqual(len(rows),64)
        self.assertEqual(len({r[0] for r in rows}),64)
        self.assertTrue(all(8<=sum(v.state=="open" for v in r[2].values())<=12 for r in rows))
        self.assertEqual(rows,list(f.fixtures()))


if __name__=="__main__":
    unittest.main()
