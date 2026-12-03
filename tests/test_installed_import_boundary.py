import unittest
from copy import deepcopy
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

    def test_review_snapshot_rejects_unreviewed_drift(self):
        rows = [{"module": "remetheon", "source": "remetheon/__init__.py",
                 "status": "imported", "disposition": "importable",
                 "origin": "remetheon/__init__.py", "blocked_events": []},
                {"module": "remetheon.web", "source": "remetheon/web.py",
                 "status": "missing_import", "missing": "models",
                 "disposition": "missing_checkout_only_blocker", "blocked_events": []}]
        payload = {r["source"]: "a" * 64 for r in rows}
        review = {"schema": "remetheon.installed-import-review/1",
                  "production_metadata_approved": False, "module_count": 2,
                  "imported_count": 1, "module_results_sha256": b.report_digest(rows),
                  "payload_sha256": b.report_digest(payload),
                  "known_failures": [{**rows[1], "source_sha256": "a" * 64}]}
        self.assertEqual(b.review_errors(rows, payload, review), [])
        for k, v in (("origin", "other.py"), ("blocked_events", ["open:write"]),
                     ("status", "timeout")):
            changed = deepcopy(rows)
            changed[0][k] = v
            self.assertTrue(b.review_errors(changed, payload, review))
        changed = deepcopy(rows)
        changed[1]["missing"] = "other"
        self.assertIn("known failure set differs", b.review_errors(changed, payload, review))
        changed = deepcopy(rows)
        changed[1].update(status="imported", disposition="importable")
        self.assertTrue(b.review_errors(changed, payload, review))
        changed = dict(payload)
        changed["remetheon/web.py"] = "b" * 64
        self.assertIn("complete payload ledger differs", b.review_errors(rows, changed, review))
        self.assertTrue(b.review_errors(rows[:1], payload, review))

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
