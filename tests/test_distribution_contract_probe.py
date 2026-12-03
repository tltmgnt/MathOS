import unittest
import tomllib
from tools import distribution_contract_probe as p


class ContractTests(unittest.TestCase):
    def test_explicit_package_data_and_provisional_metadata(self):
        data = {"remetheon/__init__.py": b"", "remetheon/research/__init__.py": b"",
                "remetheon/research/fixture.json": b"{}", "remetheon/assets/index.html": b"",
                p.OLD + "/__init__.py": b"", "remetheonx/__init__.py": b""}
        c = tomllib.loads(p.configuration(data))
        self.assertEqual(c["project"]["name"], p.DIST)
        self.assertEqual(c["project"]["version"], "0.0.0")
        self.assertEqual(c["project"]["dependencies"], [])
        self.assertEqual(c["project"]["scripts"], p.SCRIPTS)
        self.assertEqual(c["tool"]["setuptools"]["package-data"],
                         {"remetheon": ["assets/index.html"],
                          "remetheon.research": ["fixture.json"]})

    def test_unowned_python_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside explicit package"):
            p.package_layout({"remetheon/__init__.py": b"", "remetheon/loose/file.py": b""})

    def test_absolute_import_inventory(self):
        data = {"remetheon/__init__.py":
                b"import json\nimport external.mod\nfrom tools import helper\nfrom . import local\n"}
        r = p.import_inventory(data, {"tools", "remetheon"})
        self.assertEqual(set(r), {"external", "tools"})
        self.assertEqual(r["tools"]["classification"], "other_checkout_root")
        self.assertEqual(r["external"]["sites"][0]["line"], 2)


if __name__ == "__main__":
    unittest.main()
