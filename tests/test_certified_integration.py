import copy
import json
import unittest

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.lifecycle import quarantine
from remetheon.memory.store import _h
from remetheon.memory.cross_domain_discovery import PROVED
from remetheon.memory.certified_integration import (
    _json, plan_transformations, verify_chain, export_proof, verify_bundle,
    replay_and_admit, integrated_discovery,
)

CHAIN = [[1, -2], [-1, 2], [2, -3], [-2, 3], [1, -1], [1, -2, -2]]
GOAL = {"variables": ["x1", "x3"], "rhs": 0}


class CertifiedIntegration(unittest.TestCase):
    def setUp(self):
        self.k = Knowledge(":memory:")
        self.addCleanup(self.k.close)

    def test_roundtrip_and_nonaffine(self):
        c = plan_transformations(3, CHAIN)
        self.assertEqual([s["rule"] for s in c["steps"]],
                         ["cnf-normalize", "cnf-to-affine", "affine-to-cnf"])
        self.assertTrue(verify_chain(c))
        self.assertEqual(c, plan_transformations(3, CHAIN))
        c = plan_transformations(2, [[1, 2]])
        self.assertTrue(verify_chain(c))
        self.assertNotIn("cnf-to-affine", [s["rule"] for s in c["steps"]])
        self.assertTrue(verify_chain(plan_transformations(0, [[]])))
        self.assertTrue(verify_chain(plan_transformations(0, [])))

    def test_chain_tampering(self):
        chain = plan_transformations(3, CHAIN)
        for mutate in (
            lambda c: c["steps"].reverse(),
            lambda c: c["steps"][0].update(rule="unknown"),
            lambda c: c["steps"][1]["witness"].update(dimension=0),
            lambda c: c["end"].update(clauses=[]),
            lambda c: c["steps"][0]["after"].update(n=2),
        ):
            bad = copy.deepcopy(chain)
            mutate(bad)
            self.assertFalse(verify_chain(bad))

    def test_portable_replay_and_admission(self):
        before = self.k.memory.export()
        b = export_proof(self.k, 3, CHAIN, GOAL)
        self.assertEqual(b["body"]["source_status"], PROVED)
        self.assertEqual(before, self.k.memory.export())
        other = Knowledge(":memory:")
        self.addCleanup(other.close)
        portable = json.loads(json.dumps(b))
        self.assertTrue(verify_bundle(other.registry, portable))
        lid = replay_and_admit(other, portable)
        self.assertIsNotNone(other.lookup(lid))
        quarantine(other, lid)
        self.assertTrue(verify_bundle(other.registry, portable))
        with self.assertRaises(ValueError):
            replay_and_admit(other, portable)

    def test_rehashed_tampering(self):
        b = export_proof(self.k, 3, CHAIN, GOAL)
        for mutate in (
            lambda body: body.update(source_status="COUNTERMODEL_FOUND"),
            lambda body: body["goal"].update(rhs=1),
            lambda body: body["evidence"].update(sat_certificate={"proof": [[1]]}),
            lambda body: body["chain"]["start"].update(clauses=[]),
        ):
            bad = copy.deepcopy(b)
            mutate(bad["body"])
            bad["sha256"] = _h(_json(bad["body"]))
            self.assertFalse(verify_bundle(self.k.registry, bad))
            with self.assertRaises(ValueError):
                replay_and_admit(self.k, bad)

    def test_statuses_and_bounds(self):
        opposite = {**GOAL, "rhs": 1}
        for n, cnf, goal, status in (
            (3, CHAIN, opposite, "COUNTERMODEL_FOUND"),
            (3, [[1], [-1]], GOAL, "INCONSISTENT_AXIOMS"),
            (2, [[1, 2]], {"variables": [], "rhs": 0}, PROVED),
            (0, [], {"variables": [], "rhs": 0}, PROVED),
        ):
            b = export_proof(self.k, n, cnf, goal)
            self.assertEqual(b["body"]["source_status"], status)
            self.assertTrue(verify_bundle(self.k.registry, b))
        with self.assertRaises(ValueError):
            plan_transformations(7, [])
        with self.assertRaises(ValueError):
            integrated_discovery(self.k, 3, CHAIN, limit=25)

    def test_integrated_discovery(self):
        report = integrated_discovery(self.k, 3, CHAIN, limit=14)
        self.assertEqual(len(report["records"]), 14)
        self.assertEqual(report["verified"], 3)
        self.assertFalse(report["truncated"])
        self.assertTrue(all(verify_bundle(self.k.registry, b) for b in report["records"]))
        self.assertEqual(integrated_discovery(self.k, 1, [[]])["stop_reason"], "inconsistent_seed")


if __name__ == "__main__":
    unittest.main()
