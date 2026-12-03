import itertools
import json
import random
import tempfile
import unittest
from pathlib import Path

from remetheon.memory.open_research import (
    solve_sat, verify_sat, solve_linear, verify_linear, parity_cnf,
    prove_parity, verify_parity, prove_equivalence, verify_chain,
    export_bundle, verify_bundle, normalize, parity_objectives,
)
from remetheon.memory.open_affine import recognize, verify_recognition
from remetheon.memory.open_agenda import ResearchAgenda


class OpenResearchTests(unittest.TestCase):
    def test_large_symbolic_instances(self):
        n = 160
        f = [[i] for i in range(1, n + 1)]
        evidence = prove_parity(n, f, list(range(1, n + 1)), 0)
        self.assertEqual(evidence["status"], "proved")
        self.assertTrue(verify_parity(n, f, range(1, n + 1), 0, evidence))
        k, clauses = parity_cnf(n, range(1, n + 1), 0)
        self.assertEqual(k, 2 * n - 1)
        self.assertEqual(len(clauses), 4 * (n - 1) + 1)
        # Exceed v1 clause and literal caps without model enumeration.
        g = [[1] * 8 for _ in range(200)]
        self.assertTrue(verify_sat(n, g, solve_sat(n, g)))

    def test_gaussian_certificates(self):
        n = 256
        rows = [(1 << i, i % 2) for i in range(n)]
        result = solve_linear(n, rows)
        self.assertTrue(verify_linear(n, rows, result))
        self.assertEqual(result["status"], "sat")
        bad = rows + [(1, 1)]
        proof = solve_linear(n, bad)
        self.assertEqual(proof["status"], "unsat")
        self.assertTrue(verify_linear(n, bad, proof))
        self.assertFalse(verify_linear(n, bad, {"status": "unsat", "support": [0]}))

    def test_reference_solver_against_small_oracle(self):
        rng = random.Random(358)
        for n in range(1, 5):
            for _ in range(30):
                f = [[rng.choice((-1, 1)) * rng.randint(1, n)
                      for _ in range(rng.randrange(4))]
                     for _ in range(rng.randrange(9))]
                models = [a for a in range(1 << n)
                          if all(any(bool(a & (1 << (abs(x)-1))) == (x > 0)
                                     for x in c) for c in f)]
                result = solve_sat(n, f)
                self.assertEqual(result["status"], "sat" if models else "unsat")
                self.assertTrue(verify_sat(n, f, result))
                report = recognize(n, f)
                self.assertTrue(verify_recognition(n, f, report))
                affine = bool(models) and all(
                    a ^ b ^ models[0] in models for a in models for b in models)
                self.assertEqual(report["status"],
                                 "empty" if not models else "affine" if affine else "nonaffine")

    def test_branching_rup_and_tamper(self):
        f = [[1, 2], [1, -2], [-1, 2], [-1, -2]]
        result = solve_sat(2, f)
        self.assertEqual(result["status"], "unsat")
        self.assertGreater(len(result["rup"]), 1)
        self.assertTrue(verify_sat(2, f, result))
        self.assertFalse(verify_sat(2, f, {"status": "unsat", "rup": [[]]}))

    def test_long_transformation_chain_and_bundle(self):
        n = 12
        a, b = [[1], [2], [1, -1]], [[2], [1]]
        ea = prove_equivalence(n, a, b)
        eb = prove_equivalence(n, b, a)
        edges = [{"before": a, "after": b, "evidence": ea},
                 {"before": b, "after": a, "evidence": eb}] * 20
        self.assertTrue(verify_chain(n, a, iter(edges), a))
        self.assertFalse(verify_chain(n, a, iter(edges[1:]), a))
        bundle = export_bundle(n, a, [b, a] * 6, [1, 2], 0)
        portable = json.loads(json.dumps(bundle))
        self.assertTrue(verify_bundle(portable))
        portable["rhs"] = 1
        self.assertFalse(verify_bundle(portable))
        with self.assertRaises(ValueError):
            prove_equivalence(n, a, [[-1]])

    def test_symbolic_affine_recognition(self):
        n = 48
        f = [[i] for i in range(1, n + 1)]
        report = recognize(n, f)
        self.assertEqual(report["status"], "affine")
        self.assertEqual(len(report["rows"]), n)
        self.assertTrue(verify_recognition(n, f, report))
        report["rows"][0][1] ^= 1
        self.assertFalse(verify_recognition(n, f, report))
        g = [[1, 2]]
        r = recognize(8, g)
        self.assertEqual(r["status"], "nonaffine")
        self.assertTrue(verify_recognition(8, g, r))

    def test_agenda_resumes_beyond_legacy_limits(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "agenda.sqlite"
            a = ResearchAgenda(path, 8, [[1]])
            first = list(itertools.islice(a.run(), 26))
            a.close()
            a = ResearchAgenda(path, 8, [[1]])
            second = list(itertools.islice(a.run(), 20))
            self.assertEqual(len(list(a.replay())), 46)
            expected = list(itertools.islice(parity_objectives(8), 46))
            self.assertEqual([(tuple(r["variables"]), r["rhs"])
                              for r in first + second], expected)
            a.close()

    def test_solver_injection_rejects_false_certificate(self):
        with self.assertRaises(ValueError):
            prove_parity(8, [[1]], [1], 1,
                         solver=lambda n, f: {"status": "unsat", "rup": [[]]})

    def test_normalization(self):
        self.assertEqual(normalize(12, [[1, 1], [2, -2], [1]]), ((1,),))


if __name__ == "__main__":
    unittest.main()
