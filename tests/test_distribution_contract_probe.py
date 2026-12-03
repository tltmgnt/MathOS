import argparse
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

    def test_usage_wrapping_preserves_help_body_and_option_tokens(self):
        names = ["probe-remetheon-benchmark", "probe-legacy-benchmark"]
        raw = []
        for name in names:
            parser = argparse.ArgumentParser(prog=name, description="Evidence benchmark",
                formatter_class=lambda prog: argparse.HelpFormatter(prog, width=78))
            for opt in ("seed", "random-count", "steps", "seconds", "checkpoint", "audit"):
                parser.add_argument("--" + opt)
            raw.append(parser.format_help())
        self.assertNotEqual(raw[0].replace(names[0], "probe-benchmark"),
                            raw[1].replace(names[1], "probe-benchmark"))
        a, b = [p.normalized_help(r, n) for r, n in zip(raw, names)]
        self.assertEqual(a, b)
        self.assertNotEqual(a, p.normalized_help(raw[1].replace("--seed", "--other", 1), names[1]))
        self.assertNotEqual(a, p.normalized_help(raw[1].replace("Evidence benchmark", "Other text"), names[1]))
        with self.assertRaises(ValueError):
            p.normalized_help(raw[1], "wrong-program")

    def test_absolute_import_inventory(self):
        data = {"remetheon/__init__.py":
                b"import json\nimport external.mod\nfrom tools import helper\nfrom . import local\n"}
        r = p.import_inventory(data, {"tools", "remetheon"})
        self.assertEqual(set(r), {"external", "tools"})
        self.assertEqual(r["tools"]["classification"], "other_checkout_root")
        self.assertEqual(r["external"]["sites"][0]["line"], 2)


if __name__ == "__main__":
    unittest.main()
