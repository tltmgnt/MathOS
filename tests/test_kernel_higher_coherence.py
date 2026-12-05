import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory import kernel_higher_coherence as h
from remetheon.memory import kernel_composition as c
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm
from remetheon.memory import portable_theorems as portable


def simulated(graph,**kwargs):
    return {**ml.contract(graph),"status":"kernel_checked"}


class HigherCoherenceTests(unittest.TestCase):
    def test_exact_recipe_binding(self):
        levels = [0,1,2]
        ids = set()
        for kind in h.KINDS:
            graph = h.goal(kind,levels)
            contract = ml.contract(graph)
            ids.add(contract["id"])
            for level in levels:
                self.assertIn("Type "+str(level),contract["goal"])
            self.assertEqual(c.dependencies(h.recipe(kind,levels)),[])
            self.assertIn(h.PROOFS[kind],c.translate(graph,h.recipe(kind,levels),[]))
            with self.assertRaises(ValueError):
                c.translate(graph,h.recipe(kind,[0,0,0]),[])
        self.assertEqual(len(ids),len(h.KINDS))
        with self.assertRaises(ValueError):
            h.goal("arbitrary",levels)
        with self.assertRaises(ValueError):
            h.goal("state_monad",[0,False,2])
        with self.assertRaises(ValueError):
            c.translate(h.goal("state_monad",levels),h.recipe("reader_kleisli",levels),[])

    def test_interchange_and_algebra_hypotheses(self):
        for kind,quantifiers,guards in (("horizontal_interchange",7,2),
                                       ("reader_algebra_morphisms",9,5)):
            graph = h.goal(kind,[0,1,2])
            root = graph["root"]
            nodes = graph["nodes"]
            for _ in range(quantifiers):
                self.assertEqual(nodes[root]["op"],"forall")
                root = nodes[root]["body"]
            for _ in range(guards):
                self.assertEqual(nodes[root]["op"],"arrow")
                root = nodes[root]["right"]
            self.assertEqual(nodes[root]["op"],
                             "forall" if kind=="horizontal_interchange" else "and")
        self.assertIn("«Unit»",ml.contract(h.goal("product_coherence",[0,1,2]))["goal"])

    def test_persistent_frontier_and_quarantine(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = tm.TheoremMemory(":memory:",mathlib_root="unused")
            self.addCleanup(memory.close)
            path = Path(directory)/"coherence.sqlite"
            with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
                lab = h.HigherCoherenceLab(path,memory)
                self.assertEqual(lab.step()["construction"],"reader_kleisli")
                rid = lab.step()["proof"]
                lab.close()
                lab = h.HigherCoherenceLab(path,memory)
                try:
                    self.assertEqual(lab.result("reader_kleisli",[0,0,0]),rid)
                    self.assertEqual(lab.step()["construction"],"reader_free_algebra")
                    self.assertEqual(lab.step()["status"],"proved")
                    lab.schedule([1,0,2])
                    while lab._work() is not None:
                        pass
                    self.assertIsNotNone(lab.result("horizontal_interchange",[1,0,2]))
                    memory.quarantine(rid,"withdrawn")
                    with self.assertRaises((ValueError,tm.ReplayFailure)):
                        lab.result("reader_kleisli",[0,0,0])
                finally:
                    lab.close()

    def test_deferred_retry(self):
        memory = tm.TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(memory.close)
        lab = h.HigherCoherenceLab(":memory:",memory)
        self.addCleanup(lab.close)
        attempted = []
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            for _ in range(24):
                event = lab.step()
                if event["status"]=="pending":
                    attempted.append(event["construction"])
        self.assertGreater(attempted.count("reader_kleisli"),1)
        self.assertTrue(any(k!="reader_kleisli" for k in attempted))
        self.assertIsNone(lab.result("reader_kleisli",[0,0,0]))
        self.assertEqual(memory.db.execute("SELECT count(*) FROM theorem_record").fetchone()[0],0)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_higher_coherence(self):
        root = os.environ["MATHOS_MATHLIB_ROOT"]
        memory = tm.TheoremMemory(":memory:",mathlib_root=root)
        other = tm.TheoremMemory(":memory:",mathlib_root=root)
        self.addCleanup(memory.close)
        self.addCleanup(other.close)
        levels = [0,1,2]
        for kind in h.KINDS:
            with self.subTest(kind=kind):
                rid = h.admit(memory,kind,levels)
                graph = h.goal(kind,levels)
                self.assertEqual(memory.replay(rid)["evidence"]["id"],ml.contract(graph)["id"])
                if kind in ("horizontal_interchange","state_monad"):
                    packet = list(portable.export_records(memory,rid))
                    self.assertEqual(portable.import_records(other,packet,rid,graph,
                                     tm.MATHLIB_PROFILE)["id"],rid)


if __name__=="__main__":
    unittest.main()
