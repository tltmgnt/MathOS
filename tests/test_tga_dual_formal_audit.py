import unittest
from tools import tga_dual_formal_audit as a


class FormalAuditTests(unittest.TestCase):
    def fixture(self):
        return "\n".join(f"'TGADual.{n}' does not depend on any axioms" for n in a.NAMES)

    def test_exact_reports(self):
        self.assertEqual(len(a.parse(self.fixture())), 14)
        changed = self.fixture().replace("does not depend on any axioms",
                                          "depends on axioms: [Classical.choice, propext]", 1)
        self.assertEqual(a.parse(changed)["TGADual.grounded_contains_enabled"],
                         ["Classical.choice", "propext"])

    def test_encoding_reports(self):
        raw = "\n".join(f"'TGACoverage.{n}' does not depend on any axioms"
                        for n in a.ENCODING_NAMES)
        self.assertEqual(len(a.parse(raw, "TGACoverage", a.ENCODING_NAMES)), 11)
        with self.assertRaises(ValueError):
            a.parse(raw, "TGADual", a.ENCODING_NAMES)

    def test_reject_missing_duplicate_or_nonstandard(self):
        raw = self.fixture()
        for altered in (raw.split("\n", 1)[1], raw + "\n" + raw,
                        raw.replace("does not depend on any axioms",
                                    "depends on axioms: [sorryAx]", 1),
                        raw.replace("does not depend on any axioms",
                                    "depends on axioms: [Custom.assumption]", 1)):
            with self.assertRaises(ValueError):
                a.parse(altered)


if __name__ == "__main__":
    unittest.main()
