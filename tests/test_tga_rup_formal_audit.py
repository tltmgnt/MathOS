import unittest
from tools import tga_rup_formal_audit as f


class RupFormalAuditTests(unittest.TestCase):
    def test_exact_axiom_inventory(self):
        output="\n".join(f"'TGARup.{name}' does not depend on any axioms" for name in f.NAMES)
        self.assertEqual(len(f.audit.parse(output,"TGARup",f.NAMES)),9)
        with self.assertRaises(ValueError):
            f.audit.parse(output.split("\n",1)[1],"TGARup",f.NAMES)
        bad=output.replace("does not depend on any axioms","depends on axioms: [sorryAx]",1)
        with self.assertRaises(ValueError):
            f.audit.parse(bad,"TGARup",f.NAMES)

    def test_unit_rejection_uses_conditional_equations(self):
        source=(f.ROOT/"formal"/f.SOURCES[-1]).read_text()
        self.assertIn("have impossible : false = true := by",source)
        self.assertIn("simpa only [checkUP, if_pos hc, if_neg hf] using h",source)
        self.assertNotIn("simp [checkUP, hc, hf] at h",source)

    def test_source_contract(self):
        source=(f.ROOT/"formal"/f.SOURCES[-1]).read_text()
        self.assertTrue(source.startswith("import TGAConcreteRefutation\n"))
        for name in f.NAMES:
            self.assertIn("#print axioms TGARup."+name,source)
        self.assertNotIn("native_decide",source)
        self.assertNotIn("sorry",source)


if __name__=="__main__":
    unittest.main()
