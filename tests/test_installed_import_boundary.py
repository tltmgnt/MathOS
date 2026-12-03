import unittest
from tools import installed_import_boundary as b


class BoundaryTests(unittest.TestCase):
    def test_module_enumeration(self):
        data = {"remetheon/__init__.py": b"", "remetheon/__main__.py": b"",
                "remetheon/thing.py": b"", "remetheon/data.json": b"{}"}
        self.assertEqual(b.modules(data), {"remetheon": "remetheon/__init__.py",
                         "remetheon.__main__": "remetheon/__main__.py",
                         "remetheon.thing": "remetheon/thing.py"})
        with self.assertRaises(ValueError):
            b.modules({"remetheon/bad-name.py": b""})

    def test_classification_preserves_unknowns(self):
        groups = {"models": {"classification": "checkout_only_blocker"},
                  "numpy": {"classification": "research_only"}}
        self.assertEqual(b.disposition({"status": "missing_import", "missing": "models.x"}, groups),
                         "missing_checkout_only_blocker")
        self.assertEqual(b.disposition({"status": "missing_import", "missing": "numpy"}, groups),
                         "missing_research_only")
        self.assertEqual(b.disposition({"status": "missing_import", "missing": "new"}, groups),
                         "unresolved_missing_import")
        self.assertEqual(b.disposition({"status": "blocked_operation"}, groups),
                         "unresolved_blocked_operation")
        self.assertEqual(b.disposition({"status": "imported"}, groups), "importable")


if __name__ == "__main__":
    unittest.main()
