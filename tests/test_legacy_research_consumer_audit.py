"""Fixtures for read-only consumer inventory; no research execution."""
import ast
import unittest

from tools import legacy_research_consumer_audit as audit


class ConsumerAuditTests(unittest.TestCase):
    def test_explicit_and_relative_imports(self):
        namespace = audit.LEGACY
        path = audit.LEGACY_PATH + "consumer.py"
        source = ("from .alpha import X\n"
                  "from . import (alpha,\n beta as B)\n"
                  f"import {namespace}.beta as b\n"
                  f"from {namespace} import alpha\n")
        rows = audit.scan_python(ast.parse(source), path, {"alpha", "beta"})
        self.assertEqual(set(rows), {(1, "relative-import", "alpha"),
                                     (2, "relative-import", "alpha"),
                                     (2, "relative-import", "beta"),
                                     (4, "absolute-import", "beta"),
                                     (5, "absolute-import", "alpha")})

    def test_canonical_relative_import_is_not_legacy(self):
        rows = audit.scan_python(ast.parse("from .alpha import X"),
                                 "remetheon/research/consumer.py", {"alpha"})
        self.assertEqual(rows, [])

    def test_dynamic_and_unresolved_imports(self):
        source = (f"import_module('{audit.LEGACY}.alpha')\n"
                  "import_module(name)\n"
                  f"from {audit.LEGACY} import *\n"
                  f"import {audit.LEGACY} as research\n"
                  f"import_module('.alpha', '{audit.LEGACY}')\n")
        rows = audit.scan_python(ast.parse(source), "tests/consumer.py", {"alpha"})
        self.assertIn((1, "literal-dynamic-import", "alpha"), rows)
        self.assertIn((2, "unresolved-dynamic-import", None), rows)
        self.assertIn((3, "unresolved-star-import", None), rows)
        self.assertIn((4, "unresolved-package-reference", None), rows)
        self.assertIn((5, "literal-dynamic-import", "alpha"), rows)
        self.assertIn((5, "unresolved-relative-dynamic-import", None), rows)

    def test_text_path_and_module_boundaries(self):
        text = (f"python -m {audit.LEGACY}.alpha\n"
                f"{audit.LEGACY_PATH}beta.py\n"
                f"{audit.LEGACY}.alpha_extra\n"
                "remetheon.research.alpha\n")
        self.assertEqual(audit.scan_text(text, {"alpha", "beta"}),
                         [(1, "literal-reference", "alpha"), (2, "literal-reference", "beta")])


if __name__ == "__main__":
    unittest.main()
