import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mathos.memory import kernel_homological_structures as h
from mathos.memory import kernel_composition as c
from mathos.memory import mathlib_adapter as ml
from mathos.memory import theorem_memory as tm
from mathos.memory import portable_theorems as portable


def simulated(graph,**kwargs):
    return {**ml.contract(graph),"status":"kernel_checked"}


class HomologicalTests(unittest.TestCase):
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
            h.goal("contracting_homotopy",[0,False,2])
        with self.assertRaises(ValueError):
            c.translate(h.goal("contracting_homotopy",levels),h.recipe("boundary_cycles",levels),[])

    def test_homotopy_invariance_universe_bindings(self):
        for levels in ([0,0,0],[0,1,2],[2,1,0]):
            graph = h.goal("homotopy_invariance",levels)
            contract = ml.contract(graph)
            self.assertIn("«Quot».«mk»",contract["goal"])
            self.assertIn("apply Quot.sound",h.proof(graph,"homotopy_invariance",levels))

    def test_exactness_and_quotient_contracts(self):
        for kind,quantifiers,guards in (("contracting_homotopy",10,4),
                                       ("homology_map",10,2),
                                       ("homotopy_invariance",8,1)):
            graph = h.goal(kind,[0,1,2])
            root = graph["root"]
            nodes = graph["nodes"]
            for _ in range(quantifiers):
                self.assertEqual(nodes[root]["op"],"forall")
                root = nodes[root]["body"]
            for _ in range(guards):
                self.assertEqual(nodes[root]["op"],"arrow")
                root = nodes[root]["right"]
        self.assertIn("«Quot»",ml.contract(h.goal("homology_factor",[0,1,2]))["goal"])
        self.assertIn("«Subtype»",ml.contract(h.goal("boundary_cycles",[0,1,2]))["goal"])
        self.assertIn("↔",ml.contract(h.goal("exactness",[0,1,2]))["goal"])

    def test_persistent_frontier_and_quarantine(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = tm.TheoremMemory(":memory:",mathlib_root="unused")
            self.addCleanup(memory.close)
            path = Path(directory)/"homological.sqlite"
            with patch("mathos.memory.mathlib_adapter.check",side_effect=simulated):
                lab = h.HomologicalLab(path,memory)
                self.assertEqual(lab.step()["construction"],"boundary_cycles")
                rid = lab.step()["proof"]
                lab.close()
                lab = h.HomologicalLab(path,memory)
                try:
                    self.assertEqual(lab.result("boundary_cycles",[0,0,0]),rid)
                    self.assertEqual(lab.step()["construction"],"chain_map")
                    self.assertEqual(lab.step()["status"],"proved")
                    lab.schedule([1,0,2])
                    while lab._work() is not None:
                        pass
                    self.assertIsNotNone(lab.result("homology_map",[1,0,2]))
                    memory.quarantine(rid,"withdrawn")
                    with self.assertRaises((ValueError,tm.ReplayFailure)):
                        lab.result("boundary_cycles",[0,0,0])
                finally:
                    lab.close()

    def test_deferred_retry(self):
        memory = tm.TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(memory.close)
        lab = h.HomologicalLab(":memory:",memory)
        self.addCleanup(lab.close)
        attempted = []
        with patch("mathos.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            for _ in range(24):
                event = lab.step()
                if event["status"]=="pending":
                    attempted.append(event["construction"])
        self.assertGreater(attempted.count("boundary_cycles"),1)
        self.assertTrue(any(k!="boundary_cycles" for k in attempted))
        self.assertIsNone(lab.result("boundary_cycles",[0,0,0]))
        self.assertEqual(memory.db.execute("SELECT count(*) FROM theorem_record").fetchone()[0],0)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_homological_structures(self):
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
                if kind in ("homology_map","contracting_homotopy"):
                    packet = list(portable.export_records(memory,rid))
                    self.assertEqual(portable.import_records(other,packet,rid,graph,
                                     tm.MATHLIB_PROFILE)["id"],rid)


if __name__=="__main__":
    unittest.main()
