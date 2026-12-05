import copy
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory import kernel_topos_logic as top
from remetheon.memory import kernel_heyting_logic as logic
from remetheon.memory import kernel_categorical_theory as cat
from remetheon.memory import kernel_composition as c
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import portable_theorems as portable
from remetheon.memory import theorem_memory as tm
from mathos.research import finite_categories as fc


def chain(n):
    return fc.poset(n,[[i,j] for i in range(n) for j in range(i,n)])


def simulated(graph,**kwargs):
    return {**ml.contract(graph),"status":"kernel_checked"}


class ToposLogicTests(unittest.TestCase):
    def test_exponentials_and_equalizers(self):
        ambient = chain(2)
        for a,b in ((0,0),(0,1),(1,0),(1,1)):
            subject, = top.discover_exponentials(ambient,a,b)
            self.assertEqual(subject[3],1 if a<=b else b)
            self.assertEqual(len(top.requirements("exponential",subject)),2)
            self.assertIn("∃",ml.contract(top.goal("exponential",subject))["goal"])
        subject, = top.discover_equalizers(ambient,0,0)
        self.assertEqual(subject[-1],0)
        with self.assertRaises(ValueError):
            list(top.discover_equalizers(ambient,0,1))

    def test_classifier_and_complete_topos_profile(self):
        a = chain(1)
        subject, = top.discover_classifiers(a)
        self.assertEqual(subject,[a,0,0,0])
        self.assertEqual(list(top.discover_classifiers(chain(2))),[])
        self.assertIsNone(top.discover_topos(chain(2)))
        bundle = top.discover_topos(a)
        self.assertEqual([key for key,_ in top.requirements("topos",bundle)],
                         ["classifier","universal","exponential","equalizer"])
        bad = copy.deepcopy(bundle)
        bad[1]["equalizers"] = []
        with self.assertRaises(ValueError):
            top.goal("topos",bad)
        bad = copy.deepcopy(bundle)
        bad[1]["products"] = []
        with self.assertRaises(ValueError):
            top.goal("topos",bad)

    def test_heyting_non_boolean_countermodel(self):
        a = chain(3)
        subject = logic.discover(a)
        p = subject[1]
        self.assertEqual(p["meet"][1][2],1)
        self.assertEqual(p["join"][1][2],2)
        self.assertEqual(p["imp"][1][0],0)
        self.assertEqual(p["imp"][1][1],2)
        self.assertEqual(list(logic.countermodels(a)),[[subject,1]])
        self.assertEqual(list(logic.countermodels(chain(2))),[])
        goal = logic.goal(*subject)
        bad = copy.deepcopy(subject)
        bad[1]["imp"][1][0] = 2
        self.assertNotEqual(goal,logic.goal(*bad))
        self.assertIn("¬",ml.contract(logic.countermodel_goal(subject,1))["goal"])
        self.assertIsNone(logic.discover(fc.poset(2,[[0,0],[1,1]])))

    def test_exact_recipe_dependency_binding(self):
        subject, = top.discover_exponentials(chain(2),1,0)
        graph = top.goal("exponential",subject)
        parts = top.requirements("exponential",subject)
        ids = ["a","b"]
        bodies = {rid:{"graph":cat.goal(key,args)} for rid,(key,args) in zip(ids,parts)}
        names = {rid:"h"+rid for rid in ids}
        self.assertEqual(top.proof(graph,"exponential",subject,ids,names,bodies),cat.FINITE_TACTIC)
        with self.assertRaises(ValueError):
            top.proof(graph,"exponential",subject,ids[::-1],names,bodies)
        for name in logic.KINDS:
            goal = logic.abstract_goal(name)
            self.assertIn("exact",c.translate(goal,logic.abstract_recipe(name),[]))
        with self.assertRaises(ValueError):
            c.translate(logic.abstract_goal("currying"),logic.abstract_recipe("modus_ponens"),[])

    def test_persistent_frontier_and_quarantine(self):
        with tempfile.TemporaryDirectory() as directory:
            m = tm.TheoremMemory(":memory:",mathlib_root="unused")
            self.addCleanup(m.close)
            categories = cat.CategoryLab(":memory:",m)
            self.addCleanup(categories.close)
            path = Path(directory)/"topos.sqlite"
            with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
                categories.add(chain(1))
                lab = top.ToposLab(path,categories)
                self.assertEqual(lab._expand()["kind"],"exponential")
                event = lab._work()
                self.assertEqual(event["status"],"kernel_checked")
                rid = lab.result(event["result"])["id"]
                lab.close()
                lab = top.ToposLab(path,categories)
                try:
                    self.assertEqual(lab._work()["status"],"exhausted")
                    for _ in logic.KINDS:
                        self.assertEqual(lab._logic()["status"],"kernel_checked")
                    self.assertEqual(lab.db.execute("SELECT count(*) FROM topos_logic_task WHERE state='proved'").fetchone()[0],len(logic.KINDS))
                    sig = lab.register("topos",top.discover_topos(chain(1)))
                    self.assertIsNotNone(lab.result(sig))
                    dep = m.replay(rid)["record"]["dependencies"][0]
                    m.quarantine(dep,"withdrawn")
                    with self.assertRaises((ValueError,tm.ReplayFailure)):
                        lab.result(event["result"])
                finally:
                    lab.close()

    def test_deferred_logic_not_admitted(self):
        m = tm.TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(m.close)
        categories = cat.CategoryLab(":memory:",m)
        self.addCleanup(categories.close)
        lab = top.ToposLab(":memory:",categories)
        self.addCleanup(lab.close)
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            self.assertEqual(lab._logic()["status"],"deferred")
        self.assertEqual(lab.db.execute("SELECT count(*) FROM topos_logic_task WHERE state='pending'").fetchone()[0],len(logic.KINDS))
        self.assertEqual(m.db.execute("SELECT count(*) FROM theorem_record").fetchone()[0],0)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_topos_and_logic(self):
        root = os.environ["MATHOS_MATHLIB_ROOT"]
        m = tm.TheoremMemory(":memory:",mathlib_root=root)
        other = tm.TheoremMemory(":memory:",mathlib_root=root)
        self.addCleanup(m.close)
        self.addCleanup(other.close)
        for name in logic.KINDS:
            rid = c.admit(m,logic.abstract_goal(name),logic.abstract_recipe(name))
            self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        a = chain(1)
        subject = top.discover_topos(a)
        rid = top.admit(m,"topos",subject)
        self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        packet = list(portable.export_records(m,rid))
        self.assertEqual(portable.import_records(other,packet,rid,top.goal("topos",subject),tm.MATHLIB_PROFILE)["id"],rid)
        exp, = top.discover_exponentials(chain(2),1,0)
        rid = top.admit(m,"exponential",exp)
        self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        subject,x = next(logic.countermodels(chain(3)))
        rid = logic.admit_countermodel(m,subject,x)
        self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        with self.assertRaises(tm.ReplayFailure):
            logic.admit_countermodel(m,subject,0)
        with self.assertRaises(tm.ReplayFailure):
            top.admit(m,"classifier",[chain(2),1,1,2])


if __name__=="__main__":
    unittest.main()
