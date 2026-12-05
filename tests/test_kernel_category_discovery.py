import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory import kernel_category_discovery as cat
from remetheon.memory import kernel_composition as c
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import portable_theorems as portable
from remetheon.memory import theorem_memory as tm


def simulated(graph, **kwargs):
    return {**ml.contract(graph), "status":"kernel_checked"}


def recipe(kind,levels):
    return {"kind":"kernel_compose","rule":"categorical_construction",
            "construction":kind,"levels":levels}


class CategoryDiscoveryTests(unittest.TestCase):
    def test_closed_exact_graphs_and_recipe_binding(self):
        levels = [0,1,2]
        ids = set()
        for kind in cat.KINDS:
            graph = cat.goal(kind,levels)
            contract = ml.contract(graph)
            ids.add(contract["id"])
            self.assertIn("Type 0",contract["goal"])
            self.assertIn("Type 1",contract["goal"])
            self.assertIn("Type 2",contract["goal"])
            self.assertEqual(c.dependencies(recipe(kind,levels)),[])
            self.assertIn(cat.PROOFS[kind],c.translate(graph,recipe(kind,levels),[]))
            with self.assertRaises(ValueError):
                c.translate(graph,recipe(kind,[0,0,0]),[])
        self.assertEqual(len(ids),len(cat.KINDS))
        with self.assertRaises(ValueError):
            cat.goal("arbitrary_source",[0,0,0])
        for bad in ([0,1], [0,False,0], [0,0,-1], [0,0,"0"]):
            with self.assertRaises(ValueError):
                cat.goal("product",bad)

    def test_universal_properties_have_existence_and_uniqueness(self):
        for kind in ("product","coproduct","dependent_product"):
            graph = cat.goal(kind,[0,0,0])
            nodes = graph["nodes"]
            self.assertTrue(any(n["op"]=="exists" for n in nodes))
            self.assertTrue(any(n["op"]=="arrow" for n in nodes))
            self.assertIn("funext",cat.proof(graph,kind,[0,0,0]))
            with self.assertRaises(ValueError):
                cat.proof(graph,"category",[0,0,0])
        vertical = ml.contract(cat.goal("vertical_naturality",[0,0,0]))["goal"]
        self.assertIn("→",vertical)
        self.assertIn("∀",vertical)

    def test_persistence_replay_and_projection_dependency(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = tm.TheoremMemory(":memory:",mathlib_root="unused")
            self.addCleanup(memory.close)
            path = Path(directory)/"category.sqlite"
            with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
                lab = cat.CategoryLab(path,memory)
                lab.schedule([1,0,2])
                event = lab.step()
                self.assertEqual(event["construction"],"category")
                source = event["proof"]
                lab.close()
                lab = cat.CategoryLab(path,memory)
                try:
                    self.assertEqual(lab.result("category",[0,0,0]),source)
                    self.assertEqual(lab.seed(source),[0])
                    while lab._work() is not None:
                        pass
                    self.assertIsNotNone(lab.result("dependent_product",[1,0,2]))
                    graph = cat.goal("category",[0,0,0])
                    target = c.projection(graph,["left"])[0]
                    rid = c.admit(memory,target,{"kind":"kernel_compose","rule":"project",
                                                "source":source,"path":["left"]})
                    self.assertIn(source,memory.replay(rid)["record"]["dependencies"])
                    memory.quarantine(source,"withdrawn")
                    with self.assertRaises((ValueError,tm.ReplayFailure)):
                        lab.result("category",[0,0,0])
                    with self.assertRaises((ValueError,tm.ReplayFailure)):
                        memory.replay(rid)
                finally:
                    lab.close()

    def test_unavailable_is_not_proved_and_retries_are_fair(self):
        memory = tm.TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(memory.close)
        lab = cat.CategoryLab(":memory:",memory)
        self.addCleanup(lab.close)
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            a,b = lab._work(),lab._work()
        self.assertEqual(a["status"],"pending")
        self.assertEqual(b["status"],"pending")
        self.assertNotEqual(a["construction"],b["construction"])
        self.assertIsNone(lab.result(a["construction"],a["levels"]))
        self.assertEqual(memory.db.execute("SELECT count(*) FROM theorem_record").fetchone()[0],0)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_category_and_universal_properties(self):
        root = os.environ["MATHOS_MATHLIB_ROOT"]
        memory = tm.TheoremMemory(":memory:",mathlib_root=root)
        other = tm.TheoremMemory(":memory:",mathlib_root=root)
        self.addCleanup(memory.close)
        self.addCleanup(other.close)
        levels = [0,1,2]
        for kind in cat.KINDS:
            with self.subTest(kind=kind):
                rid = cat.admit(memory,kind,levels)
                self.assertEqual(memory.replay(rid)["evidence"]["id"],
                                 ml.contract(cat.goal(kind,levels))["id"])
        source = cat.admit(memory,"category",levels)
        target = c.projection(cat.goal("category",levels),["left"])[0]
        rid = c.admit(memory,target,{"kind":"kernel_compose","rule":"project",
                                     "source":source,"path":["left"]})
        packet = list(portable.export_records(memory,rid))
        self.assertEqual(portable.import_records(other,packet,rid,target,tm.MATHLIB_PROFILE)["id"],rid)
        with self.assertRaises(ValueError):
            c.admit(memory,cat.goal("product",levels),recipe("coproduct",levels))


if __name__=="__main__":
    unittest.main()
