import json
import tempfile
import unittest
from pathlib import Path

from remetheon.memory.knowledge import Knowledge, benchmark_xor
from remetheon.memory.registry import RUP, XOR, HALL, encode, xor_problem
from remetheon.memory.store import _h


def problem():
    return {"id": "example", "axioms": [
        {"variables": ["a", "b"], "rhs": 0},
        {"variables": ["b", "c"], "rhs": 1}],
        "conclusion": {"variables": ["a", "c"], "rhs": 1}}


class Integration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = str(Path(self.tmp.name) / "memory.db")
        self.k = self.open()

    def open(self):
        k = Knowledge(self.path)
        self.addCleanup(k.close)
        return k

    def test_persistent_xor_hit_and_baseline(self):
        first = self.k.prove_xor(problem())
        self.assertFalse(first["memory_hit"])
        self.assertIsNotNone(first["lemma_id"])
        other = self.open()
        p = problem()
        p["id"] = "another-id"
        second = other.prove_xor(p)
        self.assertTrue(second["memory_hit"])
        self.assertEqual(first["lemma_id"], second["lemma_id"])
        self.assertEqual(second["search_calls"], 0)
        report = benchmark_xor(other, [p, p])
        self.assertTrue(report["statuses_match"])
        self.assertEqual(report["baseline_search_calls"], 2)
        self.assertEqual(report["memory_search_calls"], 0)

    def test_countermodel_and_inconsistent_not_stored(self):
        p = problem()
        p["conclusion"]["rhs"] = 0
        self.assertEqual(self.k.prove_xor(p)["status"], "COUNTERMODEL_FOUND")
        p["axioms"].append({"variables": ["a", "b"], "rhs": 1})
        self.assertEqual(self.k.prove_xor(p)["status"], "INCONSISTENT_AXIOMS")
        self.assertEqual(self.k.memory.get_verified(), [])

    def test_statement_binding_and_unknown_version(self):
        st = encode(RUP, {"cnf": [[1], [-1]], "decision": "unsat"})
        lid = self.k.admit(st, {"proof": [[]]})
        self.assertIsNotNone(self.k.lookup(lid))
        with self.assertRaises(ValueError):
            self.k.admit(encode(RUP, {"cnf": [[1]], "decision": "unsat"}), {"proof": [[]]})
        with self.assertRaises(ValueError):
            self.k.admit(encode("rup/v2", {"cnf": [[1]], "decision": "sat"}), {"model": [1]})
        with self.assertRaises(ValueError):
            self.k.admit(encode(XOR, xor_problem(problem())), {"indices": [0, 1, 2], "axiom_model": 0})

    def test_stale_and_tampered_dependency_not_reused(self):
        a = self.k.admit(encode(RUP, {"cnf": [[1]], "decision": "sat"}), {"model": [1]})
        b = self.k.admit(encode(RUP, {"cnf": [[2]], "decision": "sat"}), {"model": [2]}, dependencies=(a,))
        self.assertIsNotNone(self.k.lookup(b))
        with self.k.memory.db:
            self.k.memory.db.execute("UPDATE lemma SET checker='old' WHERE id=?", (a,))
        self.assertEqual(set(self.k.unavailable()), {a, b})
        with self.assertRaises(ValueError):
            self.k.admit(encode(RUP, {"cnf": [[3]], "decision": "sat"}), {"model": [3]}, dependencies=(b,))

    def test_rehashed_false_certificate_not_reused(self):
        first = self.k.prove_xor(problem())
        payload = json.dumps({"indices": [0], "axiom_model": 0}, sort_keys=True)
        with self.k.memory.db:
            self.k.memory.db.execute("UPDATE lemma SET certificate=?,cert_hash=? WHERE id=?",
                                     (payload, _h(payload), first["lemma_id"]))
        self.assertIsNone(self.k.lookup(first["lemma_id"]))
        second = self.k.prove_xor(problem())
        self.assertFalse(second["memory_hit"])
        self.assertTrue(second["storage_unavailable"])
        self.assertTrue(second["proof_checked"])

    def test_cyclic_provenance(self):
        a = self.k.admit(encode(RUP, {"cnf": [[1]], "decision": "sat"}), {"model": [1]})
        b = self.k.admit(encode(RUP, {"cnf": [[2]], "decision": "sat"}), {"model": [2]}, dependencies=(a,))
        with self.k.memory.db:
            self.k.memory.db.execute("INSERT INTO dep VALUES (?,?)", (a, b))
        self.assertEqual(set(self.k.unavailable()), {a, b})

    def test_hall_template_reused_on_renamed_target(self):
        # Three groups, two buckets. Every bucket pair conflicts.
        groups = [[1, 2], [3, 4], [5, 6]]
        buckets = [[1, 3, 5], [2, 4, 6]]
        from itertools import combinations
        clauses = groups + [[-x, -y] for b in buckets for x, y in combinations(b, 2)]
        cert = {"decision": "unsat", "groups": groups, "buckets": buckets}
        lid = self.k.remember_hall(6, clauses, cert)
        self.assertEqual(self.k.lookup(lid)["checker"], HALL)
        target = [[(abs(x) + 1) * (1 if x > 0 else -1) for x in c] for c in clauses]
        other = self.open()
        result = other.solve_hall(7, target, [lid], steps=100000, seconds=5)
        self.assertEqual(result["decision"], "unsat")
        self.assertTrue(any(a["report"]["decision"] == "unsat" for a in result["attempts"]))
        result = other.solve_hall(7, target[:3], [lid], steps=100000, seconds=5)
        self.assertNotEqual(result["decision"], "unsat")

    def test_bounded_discovery_replays_second_pass(self):
        first = self.k.discover_xor(problem())
        second = self.k.discover_xor(problem())
        proved = [r for r in second if r["result"]["status"] == "PROVED_FINITE_XOR_ENTAILMENT"]
        self.assertTrue(proved)
        self.assertTrue(all(r["result"]["memory_hit"] for r in proved))
        self.assertEqual([r["result"]["status"] for r in first],
                         [r["result"]["status"] for r in second])
        self.assertEqual(len(self.k.discover_xor(problem(), limit=1)), 1)


if __name__ == "__main__":
    unittest.main()
