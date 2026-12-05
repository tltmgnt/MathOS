import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.lifecycle import quarantine, revalidate, rebuild
from remetheon.memory.lean_bridge import remember_registered
from remetheon.memory.registry import RUP, LEAN, encode


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "source.db"
        self.k = self.open(self.path)

    def open(self, path):
        k = Knowledge(str(path))
        self.addCleanup(k.close)
        return k

    def add(self, var, deps=()):
        return self.k.admit(encode(RUP, {"cnf": [[var]], "decision": "sat"}),
                            {"model": [var]}, dependencies=deps)

    def test_durable_revocation_and_dependencies(self):
        a = self.add(1)
        b = self.add(2, (a,))
        c = self.add(3, (b,))
        d = self.add(4)
        quarantine(self.k, a)
        other = self.open(self.path)
        self.assertIsNone(other.lookup(c))
        self.assertIsNotNone(other.lookup(d))
        report = revalidate(other)
        self.assertEqual(set(report["quarantined"]), {a, b, c})
        self.assertEqual(report["available"], 1)
        with self.assertRaises(ValueError):
            self.add(1)

    def test_stale_checker_rebuild_and_tombstones(self):
        a = self.add(1)
        b = self.add(2, (a,))
        c = self.add(3)
        with self.k.memory.db:
            self.k.memory.db.execute("UPDATE lemma SET checker='old' WHERE id=?", (a,))
        self.assertEqual(set(revalidate(self.k)["quarantined"]), {a, b})
        dest = self.path.with_name("rebuilt.db")
        report = rebuild(self.k, dest)
        self.assertEqual(report["imported"], 1)
        self.assertEqual(set(report["skipped"]), {a, b})
        fresh = self.open(dest)
        self.assertIsNotNone(fresh.lookup(c))
        with self.assertRaises(ValueError):
            fresh.admit(encode(RUP, {"cnf": [[1]], "decision": "sat"}), {"model": [1]})
        with self.assertRaises(FileExistsError):
            rebuild(self.k, dest)

    def test_valid_dependency_order_rebuild(self):
        a = self.add(1)
        b = self.add(2, (a,))
        dest = self.path.with_name("new.db")
        self.assertEqual(rebuild(self.k, dest), {"imported": 2, "skipped": []})
        self.assertEqual(self.open(dest).lookup(b)["dependencies"], [a])

    def test_lean_unavailable_fails_closed(self):
        with patch("mathos.research.lean_first._lean_executable",
                   side_effect=RuntimeError("not installed")):
            with self.assertRaises(RuntimeError):
                remember_registered(self.k, "SAT1_LENGTH")
            self.assertFalse(self.k.registry.verify(
                encode(LEAN, {"claim_id": "SAT1_LENGTH"}), {}))
        self.assertEqual(self.k.memory.get_verified(), [])

    def test_unregistered_lean_source_cannot_execute(self):
        with patch("mathos.research.lean_first._lean_executable") as tool:
            with self.assertRaises(ValueError):
                remember_registered(self.k, "UNKNOWN")
            self.assertFalse(self.k.registry.verify(
                encode(LEAN, {"claim_id": "../evil", "source": "evil.lean"}), {}))
            tool.assert_not_called()

    @unittest.skipUnless(os.environ.get("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_real_registered_kernel_replay_and_reopen(self):
        lid = remember_registered(self.k, "SAT1_LENGTH")
        record = self.open(self.path).lookup(lid)
        self.assertIsNotNone(record)
        self.assertEqual(record["certificate"]["formal_result"]["status"],
                         "KERNEL_CHECKED_SCOPE_ONLY")
        import json
        claim = json.loads(record["statement"])["claim"]
        claim["expected_type"] = "False"
        self.assertFalse(self.k.registry.verify(encode(LEAN, claim), record["certificate"]))
        quarantine(self.k, lid)
        self.assertIsNone(self.open(self.path).lookup(lid))


if __name__ == "__main__":
    unittest.main()
