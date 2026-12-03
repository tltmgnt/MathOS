"""Exercise native differential checkpoints with SQLite and real scoped budgets."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from remetheon.memory.theorem_memory import _digest, _json
from remetheon.proof_analysis.research_cost import limit_discovery_cost
from mathos.research import continuous_invariants as c
from mathos.research import differential_relations as r
from mathos.research.dynamics_polynomial_oracle import _poly, oracle


OSC = r.problem(c.vector_field(2, [_poly(((0, 1), 1)), _poly(((1, 0), -1))]),
                _poly(((1, 0), 1)))
CUBIC = r.problem(c.vector_field(1, [_poly(((0,), 1))]), _poly(((3,), 1)))
CAP = 100000


def connect(path, problem=OSC):
    db = sqlite3.connect(path)
    try:
        return db, r.DifferentialRelationResearch(SimpleNamespace(db=db), problem)
    except BaseException:
        db.close()
        raise


def raw(engine):
    return engine.db.execute("SELECT state,checksum FROM differential_relation_project WHERE id=?",
                             (engine.project,)).fetchone()


class DifferentialCheckpointRegressionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "checkpoint.sqlite"
        self.db, self.engine = connect(self.path)
        self.addCleanup(lambda: self.db.close())

    def reopen(self):
        self.db.close()
        self.db, self.engine = connect(self.path)

    def test_every_insufficient_budget_preserves_checkpoint(self):
        reference_db, reference = connect(":memory:")
        self.addCleanup(reference_db.close)
        for status in ("progress", "progress", "closed", "closed"):
            expected = reference.step(work_cap=CAP)
            self.assertEqual(expected["status"], status)
            required = expected["usage"]["charged_work_units"]
            before = raw(self.engine)
            for cap in range(required):
                event = self.engine.step(work_cap=cap)
                self.assertEqual(event["status"], "deferred", (status, cap))
                self.assertLessEqual(event["usage"]["charged_work_units"], cap)
                self.assertGreater(event["usage"]["denied_work_charges"], 0)
                self.assertEqual(event["usage"]["checker_calls"], 0)
                self.assertEqual(raw(self.engine), before)
                self.assertFalse(self.db.in_transaction)
            self.reopen()
            self.assertEqual(raw(self.engine), before)
            actual = self.engine.step(work_cap=required)
            self.assertEqual(actual["status"], status)
            self.assertEqual(actual["certificate"], expected["certificate"])
            self.assertEqual(actual["usage"]["charged_work_units"], required)
            self.assertEqual(raw(self.engine), raw(reference))
        item = actual["certificate"]
        self.assertEqual(item["operator"], _poly(((0,), 1), ((2,), 1)))
        oracle({"kind": "differential_relation", "inputs": OSC}, {"native": item})

    def test_nested_budget_denial_is_atomic(self):
        before = raw(self.engine)
        with limit_discovery_cost(work_cap=1, check_cap=0) as outer:
            event = self.engine.step(work_cap=CAP)
            self.assertEqual(event["status"], "deferred")
            for key in ("charged_work_units", "denied_work_charges", "checker_calls"):
                self.assertEqual(event["usage"][key], outer.snapshot()[key])
            self.assertEqual(outer.snapshot()["charged_work_units"], 1)
        self.assertEqual(raw(self.engine), before)
        self.assertEqual(self.engine.step(work_cap=CAP)["status"], "progress")

    def test_transaction_abort_and_retry(self):
        before = raw(self.engine)
        self.db.execute("""CREATE TRIGGER interrupt_checkpoint BEFORE UPDATE ON differential_relation_project
                         BEGIN SELECT RAISE(ABORT,'injected checkpoint failure'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.engine.step(work_cap=CAP)
        self.assertEqual(raw(self.engine), before)
        self.assertFalse(self.db.in_transaction)
        self.db.execute("DROP TRIGGER interrupt_checkpoint")
        self.reopen()
        self.assertEqual(raw(self.engine), before)
        self.assertEqual(self.engine.step(work_cap=CAP)["status"], "progress")

    def test_corrupt_checksum_rejected_after_restart(self):
        self.engine.step(work_cap=CAP)
        with self.db:
            self.db.execute("UPDATE differential_relation_project SET checksum=? WHERE id=?",
                            ("0"*64, self.engine.project))
        self.reopen()
        with self.assertRaisesRegex(ValueError, "invalid differential relation checkpoint"):
            self.engine.step(work_cap=CAP)

    def test_rehashed_false_certificate_rechecked(self):
        for _ in range(3):
            event = self.engine.step(work_cap=CAP)
        self.assertEqual(event["status"], "closed")
        state = json.loads(raw(self.engine)[0])
        state["certificate"]["operator"] = _poly(((0,), 2), ((2,), 1))
        with self.db:
            self.db.execute("UPDATE differential_relation_project SET state=?,checksum=? WHERE id=?",
                            (_json(state), _digest(state), self.engine.project))
        self.reopen()
        with self.assertRaisesRegex(ValueError, "nonzero differential relation"):
            self.engine.step(work_cap=CAP)
        self.assertEqual(r.verify(OSC, state["certificate"], work_cap=CAP)["status"], "rejected")

    def test_interleaved_projects_and_reopen(self):
        other = r.DifferentialRelationResearch(SimpleNamespace(db=self.db), CUBIC)
        self.assertNotEqual(other.project, self.engine.project)
        before = raw(other)
        self.engine.step(work_cap=CAP)
        self.assertEqual(raw(other), before)
        for _ in range(2):
            self.assertEqual(other.step(work_cap=CAP)["status"], "progress")
        first, second = raw(self.engine), raw(other)
        self.reopen()
        other = r.DifferentialRelationResearch(SimpleNamespace(db=self.db), CUBIC)
        self.assertEqual(raw(self.engine), first)
        self.assertEqual(raw(other), second)
        for _ in range(3):
            event = other.step(work_cap=CAP)
        self.assertEqual(event["status"], "closed")
        self.assertEqual(event["certificate"]["operator"], _poly(((4,), 1)))
        oracle({"kind": "differential_relation", "inputs": CUBIC}, {"native": event["certificate"]})
        self.assertEqual(raw(self.engine), first)


if __name__ == "__main__":
    unittest.main()
