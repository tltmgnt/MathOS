import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory import kernel_universal_structures as u
from remetheon.memory import kernel_composition as c
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import portable_theorems as portable
from remetheon.memory import theorem_memory as tm


def simulated(graph,**kwargs):
    return {**ml.contract(graph),"status":"kernel_checked"}


class UniversalStructureTests(unittest.TestCase):
    def test_exact_closed_constructions(self):
        levels = [0,1,2]
        ids = set()
        for kind in u.KINDS:
            graph = u.goal(kind,levels)
            contract = ml.contract(graph)
            ids.add(contract["id"])
            for level in levels:
                self.assertIn("Type "+str(level),contract["goal"])
            self.assertTrue(any(n["op"]=="exists" for n in graph["nodes"]))
            recipe = u.recipe(kind,levels)
            self.assertEqual(c.dependencies(recipe),[])
            self.assertIn(u.PROOFS[kind],c.translate(graph,recipe,[]))
            with self.assertRaises(ValueError):
                c.translate(graph,u.recipe(kind,[0,0,0]),[])
        self.assertEqual(len(ids),len(u.KINDS))
        with self.assertRaises(ValueError):
            u.goal("unknown",levels)
        with self.assertRaises(ValueError):
            u.goal("pullback",[0,1,-1])
        with self.assertRaises(ValueError):
            c.translate(u.goal("pullback",levels),u.recipe("pushout",levels),[])

    def test_diagram_quotient_and_dependent_obligations(self):
        for kind in ("equalizer","pullback","diagram_limit"):
            self.assertIn("«Subtype»",ml.contract(u.goal(kind,[0,0,0]))["goal"])
        for kind in ("coequalizer","pushout","diagram_colimit"):
            self.assertIn("«Quot»",ml.contract(u.goal(kind,[0,0,0]))["goal"])
            self.assertIn("Quot.inductionOn",u.PROOFS[kind])
        self.assertIn("«Sigma»",ml.contract(u.goal("diagram_colimit",[0,0,0]))["goal"])
        self.assertIn("hid",u.PROOFS["yoneda_element"])

    def test_unbounded_level_cursor(self):
        levels = [0,0,0]
        actual = []
        for _ in range(35):
            actual.append(tuple(levels))
            levels = u.next_levels(levels)
        expected = [(a,b,h-a-b) for h in range(5)
                    for a in range(h+1) for b in range(h-a+1)]
        self.assertEqual(actual,expected)
        self.assertEqual(levels,[0,0,5])

    def test_persistence_and_quarantine(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = tm.TheoremMemory(":memory:",mathlib_root="unused")
            self.addCleanup(memory.close)
            path = Path(directory)/"universal.sqlite"
            with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
                lab = u.UniversalLab(path,memory)
                self.assertEqual(lab.step()["construction"],"equalizer")
                rid = lab.step()["proof"]
                lab.close()
                lab = u.UniversalLab(path,memory)
                try:
                    self.assertEqual(lab.result("equalizer",[0,0,0]),rid)
                    self.assertEqual(lab.step()["construction"],"pullback")
                    self.assertEqual(lab.step()["status"],"proved")
                    lab.schedule([1,0,2])
                    while lab._work() is not None:
                        pass
                    self.assertIsNotNone(lab.result("diagram_colimit",[1,0,2]))
                    memory.quarantine(rid,"withdrawn")
                    with self.assertRaises((ValueError,tm.ReplayFailure)):
                        lab.result("equalizer",[0,0,0])
                finally:
                    lab.close()

    def test_deferred_candidates_retry_despite_expansion(self):
        memory = tm.TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(memory.close)
        lab = u.UniversalLab(":memory:",memory)
        self.addCleanup(lab.close)
        attempted = []
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            for _ in range(20):
                event = lab.step()
                if event["status"]=="pending":
                    attempted.append((event["construction"],event["levels"]))
        self.assertGreater(attempted.count(("equalizer",[0,0,0])),1)
        self.assertTrue(any(name!="equalizer" for name,_ in attempted))
        self.assertIsNone(lab.result("equalizer",[0,0,0]))
        self.assertEqual(memory.db.execute("SELECT count(*) FROM theorem_record").fetchone()[0],0)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_universal_constructions_and_portability(self):
        root = os.environ["MATHOS_MATHLIB_ROOT"]
        memory = tm.TheoremMemory(":memory:",mathlib_root=root)
        other = tm.TheoremMemory(":memory:",mathlib_root=root)
        self.addCleanup(memory.close)
        self.addCleanup(other.close)
        levels = [0,1,2]
        ids = {}
        for kind in u.KINDS:
            with self.subTest(kind=kind):
                rid = u.admit(memory,kind,levels)
                ids[kind] = rid
                self.assertEqual(memory.replay(rid)["evidence"]["id"],
                                 ml.contract(u.goal(kind,levels))["id"])
        for kind in ("diagram_limit","diagram_colimit","yoneda_element"):
            if kind not in ids:
                continue
            rid = ids[kind]
            packet = list(portable.export_records(memory,rid))
            self.assertEqual(portable.import_records(other,packet,rid,u.goal(kind,levels),
                             tm.MATHLIB_PROFILE)["id"],rid)


if __name__=="__main__":
    unittest.main()
