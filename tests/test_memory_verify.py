import itertools
import json
import random
import tempfile
import unittest
from pathlib import Path

from remetheon.memory.store import MathMemory, _h
from remetheon.verify.rup import parse_dimacs, check_refutation, check_model, CheckError

CNF = [[1, 2], [1, -2], [-1, 2], [-1, -2]]
GOOD = [[1], []]
BAD = [[3], []]


def statement(cnf):
    return json.dumps({"claim": "unsat", "cnf": cnf}, sort_keys=True)


def toy(stmt, cert):
    return stmt == statement(cert["cnf"]) and check_refutation(cert["cnf"], cert["proof"])


class Rup(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(check_refutation(CNF, GOOD))

    def test_corrupted_controls_rejected(self):
        for bad in (BAD, [[1]], [[]], [[-1, 2], []], GOOD + [[1]], [[1, -1], []]):
            self.assertFalse(check_refutation(CNF, bad), bad)

    def test_sat_model(self):
        cnf = [[1, 2], [-1, 2]]
        self.assertTrue(check_model(cnf, [2]))
        self.assertFalse(check_model(cnf, [-2]))
        self.assertFalse(check_model(cnf, [-2, 2]))
        self.assertFalse(check_model(cnf, [0, 2]))
        self.assertFalse(check_model(cnf, [True, 2]))

    def test_budget(self):
        with self.assertRaises(CheckError):
            check_refutation(CNF, GOOD, max_steps=1)
        with self.assertRaises(CheckError):
            check_refutation([[1] * 100], [[]], max_steps=10)

    def test_parser_fuzz_never_crashes_uncontrolled(self):
        rnd = random.Random(0)
        alpha = "pcnf 0123-9\n\t%x"
        for _ in range(3000):
            t = "".join(rnd.choice(alpha) for _ in range(rnd.randint(0, 60)))
            try:
                parse_dimacs(t)
            except CheckError:
                pass

    def test_parser_contract(self):
        self.assertEqual(parse_dimacs("c test\np cnf 2 2\n1\n-2 0\n0"), (2, [[1, -2], []]))
        for text in ("p cnf x 0", "p cnf 1 -1", "p cnf -1 0", "p cnf 0 1\n1 0",
                     "1 0", "p cnf 1 1", "p cnf 1 0\np cnf 1 0", "p cnf 1 1\n1"):
            with self.subTest(text=text), self.assertRaises(CheckError):
                parse_dimacs(text)

    def test_deterministic(self):
        self.assertEqual([check_refutation(CNF, GOOD) for _ in range(5)], [True] * 5)
        self.assertTrue(check_refutation([[1, 1], [-1]], [[]]))
        self.assertTrue(check_refutation(CNF, (iter(c) for c in GOOD)))
        with self.assertRaises(CheckError):
            check_refutation([[0]], [[]])

    def test_random_unsat_proofs_never_falsely_accepted(self):
        rnd = random.Random(1)
        for _ in range(300):
            cnf = [[rnd.choice([-1, 1]) * rnd.randint(1, 4) for _ in range(3)] for _ in range(4)]
            sat = any(check_model(cnf, [v if b else -v for v, b in zip(range(1, 5), bits)])
                      for bits in itertools.product([0, 1], repeat=4))
            if sat:
                for proof in ([[]], [[1], []], [[-2], []], [[1, 2], [1], []]):
                    self.assertFalse(check_refutation(cnf, proof))


class Memory(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.m = self.open("a.db")
        self.st = statement(CNF)
        self.cert = {"cnf": CNF, "proof": GOOD}
        self.a = self.m.add(self.st, self.cert, toy, "rup-v1", "rup")
        child = CNF + [[1, 2]]
        self.b = self.m.add(statement(child), {"cnf": child, "proof": GOOD},
                            toy, "rup-v1", "rup", (self.a,))
        self.m.add("unbound", self.cert, toy, "rup-v1", "rup")

    def open(self, name):
        m = MathMemory(str(Path(self.d.name) / name))
        self.addCleanup(m.close)
        return m

    def test_only_valid_stored(self):
        self.assertEqual(len(self.m.get_verified()), 2)
        self.assertEqual(self.m.get_verified("hall"), [])

    def test_roundtrip_rebuilds_and_audits(self):
        m2 = self.open("b.db")
        r = m2.import_(json.loads(json.dumps(self.m.export())), toy, "rup-v1")
        self.assertEqual(r, {"imported": 2, "skipped": []})
        self.assertEqual(m2.audit(toy), [])
        self.assertEqual(m2.export(), self.m.export())

    def test_tamper_digest(self):
        blob = self.m.export()
        blob["body"]["lemmas"][0][1] = "evil"
        with self.assertRaises(ValueError):
            self.open("c.db").import_(blob, toy)

    def test_tamper_with_fixed_digest_caught_by_recheck(self):
        blob = self.m.export()
        for row in blob["body"]["lemmas"]:
            c = json.loads(row[3])
            c["proof"] = BAD
            row[3] = json.dumps(c, sort_keys=True)
            row[4] = _h(row[3])
        blob["digest"] = _h(json.dumps(blob["body"], sort_keys=True))
        for m in (self.open("e.db"), self.m):
            self.assertEqual(m.import_(blob, toy)["imported"], 0)
        self.assertEqual(len(self.m.get_verified()), 2)

    def test_stale_on_checker_change(self):
        self.assertEqual(len(self.m.stale("rup-v2")), 2)
        self.assertEqual(self.m.stale("rup-v1"), [])

    def test_audit_detects_failure(self):
        self.assertEqual(set(self.m.audit(lambda s, c: False)), {self.a, self.b})
        self.m.db.execute("UPDATE lemma SET cert_hash='wrong' WHERE id=?", (self.a,))
        self.assertEqual(set(self.m.audit(toy)), {self.a, self.b})

    def test_duplicate_cannot_downgrade_or_change_dependencies(self):
        before = self.m.export()
        self.m.add(self.st, {"cnf": CNF, "proof": BAD}, toy, "rup-v2")
        self.m.add(self.st, self.cert, toy, "rup-v2", "rup", (self.b,))
        self.assertEqual(self.m.export(), before)
        with self.assertRaises(ValueError):
            self.m.add(self.st, self.cert, toy, depends_on=(self.a,))
        with self.assertRaises(ValueError):
            self.m.add(self.st, self.cert, toy, depends_on=("missing",))

    def test_cycles_not_imported(self):
        blob = self.m.export()
        blob["body"]["deps"].append([self.a, self.b])
        blob["digest"] = _h(json.dumps(blob["body"], sort_keys=True))
        self.assertEqual(self.open("cycle.db").import_(blob, toy)["imported"], 0)


if __name__ == "__main__":
    unittest.main()
