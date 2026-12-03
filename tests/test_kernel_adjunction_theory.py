import copy
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory import kernel_adjunction_theory as a
from remetheon.memory import kernel_categorical_theory as cat
from remetheon.memory import kernel_yoneda_theory as y
from remetheon.memory import kernel_composition as c
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import portable_theorems as portable
from remetheon.memory import theorem_memory as tm
from mathos.research import finite_categories as fc


def simulated(graph,**kwargs):
    return {**ml.contract(graph),"status":"kernel_checked"}


def chain(n):
    return fc.poset(n,[[i,j] for i in range(n) for j in range(i,n)])


class AdjunctionTheoryTests(unittest.TestCase):
    def test_triangle_binding_and_nontrivial_induced_constructions(self):
        src,dst = chain(2),chain(1)
        subjects = list(a.discover_adjunctions(src,dst))
        self.assertEqual(len(subjects),1)
        subject = subjects[0]
        self.assertEqual(subject[3]["objects"],[1])
        self.assertEqual(len(a.requirements("adjunction",subject)),4)
        self.assertEqual(len(a.requirements("monad",subject)),3)
        self.assertEqual(a.induced(subject,False)[1]["objects"],[1,1])
        self.assertEqual(a.induced(subject,True)[1]["objects"],[0])
        for kind in ("adjunction","monad","comonad"):
            self.assertIn("∀",ml.contract(a.goal(kind,subject))["goal"])
        bad = copy.deepcopy(subject)
        bad[4]["components"][0] = src["identities"][0]
        self.assertNotEqual(a.goal("adjunction",subject),a.goal("adjunction",bad))

    def test_functor_category_and_vertical_composition(self):
        src,dst = chain(1),chain(2)
        packet = a.functor_category(src,dst)
        self.assertEqual(packet["category"]["objects"],2)
        self.assertEqual(len(packet["category"]["arrows"]),3)
        self.assertEqual(packet["category"],dst)
        f,h = packet["objects"]
        alpha, = fc.discover_natural(src,dst,f,h)
        identity, = fc.discover_natural(src,dst,h,h)
        self.assertEqual(a.vertical(src,dst,f,h,h,alpha,identity),alpha)
        subject = [src,dst,packet]
        self.assertEqual(len(a.requirements("functor_category",subject)),8)
        bad = copy.deepcopy(packet)
        bad["category"]["comp"][0][0] = None
        with self.assertRaises(ValueError):
            a.goal("functor_category",[src,dst,bad])

    def test_yoneda_exact_dependent_scope(self):
        for kind in y.KINDS:
            levels = (1,2,2 if kind=="representable" else 3)
            graph = y.goal(kind,*levels)
            text = ml.contract(graph)["goal"]
            self.assertIn("Type 1",text)
            self.assertIn("Type 2",text)
            if kind!="representable":
                self.assertIn("Type 3",text)
            self.assertIn("exact",c.translate(graph,y.recipe(kind,*levels),[]))
            with self.assertRaises(ValueError):
                c.translate(graph,y.recipe(kind,0,*levels[1:]),[])
        self.assertIn("∃",ml.contract(y.goal("representable"))["goal"])
        with self.assertRaises(ValueError):
            y.goal("representable",0,0,1)

    def test_dependency_binding(self):
        subject, = a.discover_adjunctions(chain(2),chain(1))
        parts = a.requirements("adjunction",subject)
        ids = [str(i) for i in range(len(parts))]
        bodies = {rid:{"graph":cat.goal(key,args)} for rid,(key,args) in zip(ids,parts)}
        names = {rid:"h"+rid for rid in ids}
        graph = a.goal("adjunction",subject)
        self.assertEqual(a.proof(graph,"adjunction",subject,ids,names,bodies),cat.FINITE_TACTIC)
        with self.assertRaises(ValueError):
            a.proof(graph,"adjunction",subject,ids[::-1],names,bodies)
        with self.assertRaises(ValueError):
            a.proof(graph,"adjunction",subject,ids[:-1],names,bodies)

    def test_durable_scheduler_and_quarantine(self):
        with tempfile.TemporaryDirectory() as directory:
            m = tm.TheoremMemory(":memory:",mathlib_root="unused")
            self.addCleanup(m.close)
            categories = cat.CategoryLab(":memory:",m)
            self.addCleanup(categories.close)
            path = Path(directory)/"adjunction.sqlite"
            with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
                categories.add(chain(1))
                lab = a.AdjunctionLab(path,categories)
                sig = lab.propose_yoneda("reconstruction",1,0,2)
                self.assertEqual(lab._expand()["kind"],"adjunction")
                event = lab._work()
                self.assertEqual(event["status"],"kernel_checked")
                rid = lab.result(event["result"])["id"]
                lab.close()
                lab = a.AdjunctionLab(path,categories)
                try:
                    self.assertEqual(lab._work()["status"],"exhausted")
                    for _ in range(len(y.KINDS)+1):
                        self.assertEqual(lab._yoneda()["status"],"kernel_checked")
                    self.assertIsNotNone(lab.result(sig))
                    dep = m.replay(rid)["record"]["dependencies"][0]
                    m.quarantine(dep,"withdrawn")
                    with self.assertRaises((ValueError,tm.ReplayFailure)):
                        lab.result(event["result"])
                finally:
                    lab.close()

    def test_deferred_yoneda_not_admitted(self):
        m = tm.TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(m.close)
        categories = cat.CategoryLab(":memory:",m)
        self.addCleanup(categories.close)
        lab = a.AdjunctionLab(":memory:",categories)
        self.addCleanup(lab.close)
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            self.assertEqual(lab._yoneda()["status"],"deferred")
        self.assertEqual(m.db.execute("SELECT count(*) FROM theorem_record").fetchone()[0],0)
        self.assertEqual(lab.db.execute("SELECT count(*) FROM yoneda_task WHERE state='pending'").fetchone()[0],4)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_adjunction_monad_functor_category_and_yoneda(self):
        root = os.environ["MATHOS_MATHLIB_ROOT"]
        m = tm.TheoremMemory(":memory:",mathlib_root=root)
        other = tm.TheoremMemory(":memory:",mathlib_root=root)
        self.addCleanup(m.close)
        self.addCleanup(other.close)
        for kind in y.KINDS:
            levels = (1,0,0 if kind=="representable" else 2)
            rid = y.admit(m,kind,*levels)
            self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        subject, = a.discover_adjunctions(chain(2),chain(1))
        for kind in ("adjunction","monad","comonad"):
            rid = a.admit(m,kind,subject)
            self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        packet = list(portable.export_records(m,rid))
        self.assertEqual(portable.import_records(other,packet,rid,a.goal("comonad",subject),tm.MATHLIB_PROFILE)["id"],rid)
        src,dst = chain(1),chain(2)
        rid = a.admit(m,"functor_category",[src,dst,a.functor_category(src,dst)])
        self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        bad = copy.deepcopy(subject)
        bad[4]["components"][0] = bad[0]["identities"][0]
        with self.assertRaises(tm.ReplayFailure):
            a.admit(m,"adjunction",bad)


if __name__=="__main__":
    unittest.main()
