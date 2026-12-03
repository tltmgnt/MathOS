import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory import kernel_type_adjunctions as a
from remetheon.memory import kernel_composition as c
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm
from remetheon.memory import portable_theorems as portable


def simulated(graph,**kwargs):
    return {**ml.contract(graph),"status":"kernel_checked"}


class TypeAdjunctionTests(unittest.TestCase):
    def test_exact_recipe_binding(self):
        levels = [0,1,2]
        ids = set()
        for kind in a.KINDS:
            graph = a.goal(kind,levels)
            contract = ml.contract(graph)
            ids.add(contract["id"])
            for level in levels:
                self.assertIn("Type "+str(level),contract["goal"])
            recipe = a.recipe(kind,levels)
            self.assertEqual(c.dependencies(recipe),[])
            self.assertIn(a.PROOFS[kind],c.translate(graph,recipe,[]))
            with self.assertRaises(ValueError):
                c.translate(graph,a.recipe(kind,[0,0,0]),[])
        self.assertEqual(len(ids),len(a.KINDS))
        with self.assertRaises(ValueError):
            a.goal("arbitrary",levels)
        with self.assertRaises(ValueError):
            a.goal("reader_monad",[0,False,2])
        with self.assertRaises(ValueError):
            c.translate(a.goal("reader_monad",levels),a.recipe("product_comonad",levels),[])

    def test_abstract_triangles_have_explicit_hypotheses(self):
        graph = a.goal("adjunction_triangles",[0,1,2])
        root = graph["root"]
        nodes = graph["nodes"]
        count = 0
        while nodes[root]["op"]=="forall":
            count += 1
            root = nodes[root]["body"]
        self.assertEqual(count,14)
        for _ in range(6):
            self.assertEqual(nodes[root]["op"],"arrow")
            root = nodes[root]["right"]
        self.assertEqual(nodes[root]["op"],"and")
        for side in ("left","right"):
            self.assertEqual(nodes[nodes[root][side]]["op"],"forall")

    def test_persistent_frontier_and_quarantine(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = tm.TheoremMemory(":memory:",mathlib_root="unused")
            self.addCleanup(memory.close)
            path = Path(directory)/"adjunction.sqlite"
            with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
                lab = a.AdjunctionLab(path,memory)
                self.assertEqual(lab.step()["construction"],"currying_naturality")
                rid = lab.step()["proof"]
                lab.close()
                lab = a.AdjunctionLab(path,memory)
                try:
                    self.assertEqual(lab.result("currying_naturality",[0,0,0]),rid)
                    self.assertEqual(lab.step()["construction"],"unit_counit")
                    self.assertEqual(lab.step()["status"],"proved")
                    lab.schedule([1,0,2])
                    while lab._work() is not None:
                        pass
                    self.assertIsNotNone(lab.result("adjunction_triangles",[1,0,2]))
                    memory.quarantine(rid,"withdrawn")
                    with self.assertRaises((ValueError,tm.ReplayFailure)):
                        lab.result("currying_naturality",[0,0,0])
                finally:
                    lab.close()

    def test_deferred_retry_under_expansion(self):
        memory = tm.TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(memory.close)
        lab = a.AdjunctionLab(":memory:",memory)
        self.addCleanup(lab.close)
        attempted = []
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            for _ in range(24):
                event = lab.step()
                if event["status"]=="pending":
                    attempted.append(event["construction"])
        self.assertGreater(attempted.count("currying_naturality"),1)
        self.assertTrue(any(k!="currying_naturality" for k in attempted))
        self.assertIsNone(lab.result("currying_naturality",[0,0,0]))
        self.assertEqual(memory.db.execute("SELECT count(*) FROM theorem_record").fetchone()[0],0)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_symbolic_adjunctions(self):
        root = os.environ["MATHOS_MATHLIB_ROOT"]
        memory = tm.TheoremMemory(":memory:",mathlib_root=root)
        other = tm.TheoremMemory(":memory:",mathlib_root=root)
        self.addCleanup(memory.close)
        self.addCleanup(other.close)
        levels = [0,1,2]
        for kind in a.KINDS:
            with self.subTest(kind=kind):
                rid = a.admit(memory,kind,levels)
                graph = a.goal(kind,levels)
                self.assertEqual(memory.replay(rid)["evidence"]["id"],ml.contract(graph)["id"])
                if kind in ("adjunction_triangles","reader_monad"):
                    packet = list(portable.export_records(memory,rid))
                    self.assertEqual(portable.import_records(other,packet,rid,graph,
                                     tm.MATHLIB_PROFILE)["id"],rid)


if __name__=="__main__":
    unittest.main()
