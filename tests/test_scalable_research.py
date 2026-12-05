import copy
import random
import unittest

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.registry import encode
from remetheon.memory.lifecycle import quarantine
from remetheon.memory.mathematical_ir import knowledge_graph
from remetheon.memory.wide_xor import (
    KIND, PROVED, COUNTER, INCONSISTENT, normalize, solve, verify_result,
    WideSession, compile_cnf, extend_model,
)
from remetheon.memory.scalable_research import wide_bridge, verify_bridge, research_batch
from remetheon.verify.bounded_dpll import bounded_rup
from remetheon.verify.rup import check_model, check_refutation


def eq(names, rhs):
    return {"variables": list(names), "rhs": rhs}


def chain(n):
    names = [f"x{i:03d}" for i in range(n)]
    return {"id": "chain", "axioms": [eq(names[:1], 1)] + [
        eq(names[i:i+2], 0) for i in range(n-1)], "conclusion": eq(names[-1:], 1)}


def independent(p):
    p = normalize(p)
    names = sorted({v for e in p["axioms"] + [p["conclusion"]] for v in e["variables"]})
    def holds(e, model):
        return sum(model[v] for v in e["variables"]) % 2 == e["rhs"]
    models = counter = 0
    for a in range(1 << len(names)):
        model = {v: (a >> i) & 1 for i, v in enumerate(names)}
        if all(holds(e, model) for e in p["axioms"]):
            models += 1
            counter += not holds(p["conclusion"], model)
    return INCONSISTENT if not models else COUNTER if counter else PROVED


class ScalableResearch(unittest.TestCase):
    def setUp(self):
        self.k = Knowledge(":memory:")
        self.addCleanup(self.k.close)

    def test_wide_chain_all_statuses(self):
        p = chain(256)
        r = solve(p)
        self.assertEqual(r["status"], PROVED)
        self.assertTrue(verify_result(p, r))
        self.assertTrue(self.k.registry.verify(encode(KIND, normalize(p)), r["certificate"]))
        p["conclusion"]["rhs"] = 0
        self.assertEqual(solve(p)["status"], COUNTER)
        p["axioms"].append(eq(["x000"], 0))
        self.assertEqual(solve(p)["status"], INCONSISTENT)

    def test_seeded_small_oracle(self):
        rng = random.Random(1729)
        for _ in range(80):
            def equation():
                return eq([v for v in "abcd" if rng.randrange(2)], rng.randrange(2))
            p = {"id": "random", "axioms": [equation() for _ in range(rng.randrange(1, 7))],
                 "conclusion": equation()}
            r = solve(p)
            self.assertEqual(r["status"], independent(p))
            self.assertTrue(verify_result(p, r))

    def test_linear_encoding_and_extension(self):
        names = [f"x{i:03d}" for i in range(128)]
        p = {"id": "wide", "axioms": [eq(names, 1)], "conclusion": eq(names[:1], 0)}
        c = compile_cnf(p)
        self.assertEqual(len(c["gates"]), 127)
        self.assertEqual(len(c["cnf"]), 510)
        r = solve(p)
        self.assertEqual(r["status"], COUNTER)
        model = extend_model(c, r["certificate"]["model"])
        self.assertTrue(check_model(c["cnf"], model))
        # Exact extension and exclusion on a tiny gate truth table.
        q = {"id": "tiny", "axioms": [eq("ab", 1)], "conclusion": eq("a", 0)}
        c = compile_cnf(q)
        for a in range(4):
            model = extend_model(c, a)
            self.assertEqual(check_model(c["cnf"], model), a == 1)

    def test_incremental_basis_and_projection(self):
        p = chain(32)
        # Deliberately include a redundant row so setup has measurable XOR work.
        p["axioms"].append(eq(["x000"], 1))
        p["conclusion"] = eq(["free", "x031"], 0)
        session = WideSession(p)
        goals = [eq(["x031"], 1), eq(["free"], 0), eq(["x000"], 0)]
        for goal in goals:
            self.assertEqual(session.prove(goal)["status"], solve({**p, "conclusion": goal})["status"])
        with self.assertRaises(ValueError):
            session.prove(eq(["undeclared"], 0))
        batch = research_batch(self.k, p, goals)
        self.assertEqual(len(batch["records"]), 3)
        self.assertTrue(all(verify_bridge(self.k.registry, r) for r in batch["records"]))
        self.assertLess(batch["setup_row_xors"] + batch["query_row_xors"],
                        sum(solve({**p, "conclusion": g})["row_xors"] for g in goals))

    def test_bounded_rup_and_exhaustion(self):
        cnf = [[1, 2], [1, -2], [-1, 2], [-1, -2]]
        r = bounded_rup(cnf)
        self.assertEqual(r["status"], "verified")
        self.assertTrue(check_refutation(cnf, r["proof"]))
        self.assertEqual(bounded_rup(cnf, max_visits=1)["status"], "budget_exhausted")
        self.assertEqual(bounded_rup([[1, 2]])["status"], "satisfiable_branch")
        p = chain(80)
        r = wide_bridge(self.k, p, max_visits=1, persist=True)
        self.assertEqual(r["algebra"]["status"], PROVED)
        self.assertEqual(r["sat"]["status"], "budget_exhausted")
        self.assertIsNone(r["sat"]["certificate"])
        self.assertIsNone(r["target_id"])
        self.assertIsNotNone(self.k.lookup(r["source_id"]))

    def test_sat_replay_persistence_and_tampering(self):
        p = chain(80)
        r = wide_bridge(self.k, p, persist=True)
        self.assertEqual(r["sat"]["status"], "verified")
        self.assertTrue(verify_bridge(self.k.registry, r))
        self.assertIn(r["source_id"], self.k.lookup(r["target_id"])["dependencies"])
        self.assertTrue(any(e["cross_type"] for e in knowledge_graph(self.k)["edges"]))
        for mutate in (
            lambda b: b["compilation"]["cnf"].append([]),
            lambda b: b["algebra"]["certificate"].update(axiom_model=0),
            lambda b: b["sat"].update(certificate={"proof": [[1]]}),
            lambda b: b.update(target_id="0" * 64),
        ):
            bad = copy.deepcopy(r)
            mutate(bad)
            self.assertFalse(verify_bridge(self.k.registry, bad))
        quarantine(self.k, r["source_id"])
        self.assertIsNone(self.k.lookup(r["target_id"]))
        self.assertTrue(verify_bridge(self.k.registry, r))

    def test_bounds_and_constants(self):
        for rhs in (0, 1):
            p = {"id": "constant", "axioms": [eq([], 0)], "conclusion": eq([], rhs)}
            self.assertTrue(verify_bridge(self.k.registry, wide_bridge(self.k, p)))
        with self.assertRaises(ValueError):
            solve(chain(257))
        with self.assertRaises(ValueError):
            solve({"id": "invalid", "axioms": [eq([], True)], "conclusion": eq([], 0)})
        with self.assertRaises(ValueError):
            research_batch(self.k, chain(8), [])


if __name__ == "__main__":
    unittest.main()
