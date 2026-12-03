import ast
import unittest

from tools import pnp_namespace_audit as audit


class PnpNamespaceDependencyAuditTests(unittest.TestCase):
    def test_package_and_function_local_imports(self):
        source = ("from . import pnp_first\n"
                  "from remetheon.research import pnp_second as second\n"
                  "def example():\n"
                  "    from ." + "pnp_third import solve\n"
                  "    from " + audit.LEGACY + " import pnp_old\n")
        new, old = audit.dependencies(ast.parse(source))
        self.assertEqual(new, {"pnp_first", "pnp_second", "pnp_third"})
        self.assertIn(audit.LEGACY + ".pnp_old", old)

    def test_graph_cycle_detection(self):
        self.assertEqual(audit.cycle({"a": {"b"}, "b": set()}), [])
        self.assertTrue(audit.cycle({"a": {"b"}, "b": {"a"}}))

    def test_exact_scope_and_aliases(self):
        report = audit.audit(audit.ROOT)
        self.assertEqual(len(report["scope"]), 54)
        self.assertTrue(report["static_ok"], report)
        self.assertEqual(report["alias_counts"],
                         {"module": 27, "cli": 27, "missing": 0, "unexpected": 0})


if __name__ == "__main__":
    unittest.main()
