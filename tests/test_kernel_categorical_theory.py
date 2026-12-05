import copy
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory import kernel_categorical_abstraction as abstract
from remetheon.memory import kernel_categorical_theory as cat
from remetheon.memory import kernel_composition as c
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import portable_theorems as portable
from remetheon.memory import theorem_memory as tm
from mathos.research import finite_categories as fc


def simulated(graph, **kwargs):
    return {**ml.contract(graph),"status":"kernel_checked"}


def chain(n):
    return fc.poset(n,[[i,j] for i in range(n) for j in range(i,n)])


def constant(source,target,x):
    return fc.functor(source,target,[x]*source["objects"],
                      [target["identities"][x]]*len(source["arrows"]))


def record(graph,recipe):
    body = {"version":"theorem-memory/v1","profile":tm.MATHLIB_PROFILE,
            "graph":graph,"recipe":recipe,"dependencies":tm._dependencies(recipe)}
    return {"id":tm._digest(body),"body":body}


class CategoricalTheoryTests(unittest.TestCase):
    def test_exact_table_graph_and_shape(self):
        a = chain(2)
        goal = cat.category_goal(a)
        rendered = ml.contract(goal)["goal"]
        self.assertIn("«Fin».«val»",rendered)
        self.assertIn("«ite»",rendered)
        self.assertIn("∀",rendered)
        bad = copy.deepcopy(a)
        bad["comp"][0][0] = None
        self.assertNotEqual(goal,cat.category_goal(bad))
        with self.assertRaises(ValueError):
            c.translate(goal,cat.recipe("category",[bad],[]),[])
        bad["identities"][0] = 99
        with self.assertRaises(ValueError):
            cat.category_goal(bad)

    def test_functor_natural_and_equivalence_dependencies(self):
        a,b = chain(1),chain(2)
        f,h = constant(a,b,0),constant(a,b,1)
        n, = fc.discover_natural(a,b,f,h)
        subject = [a,b,f,h,n]
        goal = cat.goal("natural",subject)
        self.assertEqual(cat.requirements("natural",subject),
                         [("functor",[a,b,f]),("functor",[a,b,h])])
        altered = copy.deepcopy(n)
        altered["components"] = [b["identities"][0]]
        self.assertNotEqual(goal,cat.goal("natural",[a,b,f,h,altered]))
        with self.assertRaises(ValueError):
            cat.proof(goal,"natural",subject,["f","h"],{"f":"f","h":"h"},
                      {"f":{"graph":cat.functor_goal(a,b,h)},"h":{"graph":cat.functor_goal(a,b,f)}})
        e, = fc.discover_equivalences(a,a)
        parts = cat.equivalence_parts(a,a,e)
        self.assertEqual([p[0] for p in parts],["functor","functor","natural","natural"])
        bad = copy.deepcopy(e)
        bad["unit"]["status"] = "natural_transformation"
        with self.assertRaises(ValueError):
            cat.equivalence_parts(a,a,bad)

    def test_discrete_and_general_universal_properties(self):
        a = chain(2)
        product, = cat.discover_discrete(a,[0,1])
        coproduct, = cat.discover_discrete(a,[0,1],dual=True)
        terminal, = cat.discover_discrete(a,[])
        initial, = cat.discover_discrete(a,[],dual=True)
        self.assertEqual([product[3],coproduct[3],terminal[3],initial[3]],[0,1,1,0])
        for subject in (product,coproduct,terminal,initial):
            g = cat.goal("universal",subject)
            self.assertIn("∃",ml.contract(g)["goal"])
            self.assertEqual(cat.requirements("universal",subject),[("functor",subject[:3])])
        changed = copy.deepcopy(terminal)
        changed[3] = 0
        self.assertNotEqual(cat.goal("universal",changed),cat.goal("universal",terminal))

    def test_abstract_exact_scope_and_duality(self):
        for kind in abstract.KINDS:
            g = abstract.goal(kind,1,2)
            rendered = ml.contract(g)["goal"]
            self.assertIn("Type 1",rendered)
            self.assertIn("Type 2",rendered)
            self.assertIn("Exists.elim",c.translate(g,abstract.recipe(kind,1,2),[]))
            with self.assertRaises(ValueError):
                c.translate(g,abstract.recipe(kind,0,2),[])
        self.assertNotEqual(abstract.goal("product"),abstract.goal("coproduct"))
        self.assertNotEqual(abstract.goal("terminal"),abstract.goal("initial"))
        with self.assertRaises(ValueError):
            abstract.goal("product",-1,0)

    def test_persistent_frontier_and_quarantine(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"categories.sqlite"
            m = tm.TheoremMemory(":memory:",mathlib_root="unused")
            self.addCleanup(m.close)
            a = chain(1)
            with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
                lab = cat.CategoryLab(path,m)
                sig = lab.add(a)
                self.assertEqual(lab._expand()["kind"],"functor")
                result = lab._work()
                self.assertEqual(result["status"],"kernel_checked")
                rid = lab.result(result["result"])["id"]
                abstract_id = lab.propose_abstract("product",1,0)
                lab.close()
                lab = cat.CategoryLab(path,m)
                try:
                    self.assertEqual(lab.category(sig),a)
                    self.assertEqual(lab._work()["status"],"exhausted")
                    for _ in range(len(abstract.KINDS)+1):
                        self.assertEqual(lab._abstract()["status"],"kernel_checked")
                    self.assertIsNotNone(lab.result(abstract_id))
                    dep = m.replay(rid)["record"]["dependencies"][0]
                    m.quarantine(dep,"withdrawn category")
                    with self.assertRaises((ValueError,tm.ReplayFailure)):
                        lab.result(result["result"])
                finally:
                    lab.close()

    def test_deferred_backend_retains_generation_cursor(self):
        m = tm.TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(m.close)
        lab = cat.CategoryLab(":memory:",m)
        self.addCleanup(lab.close)
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            self.assertEqual(lab._generate()["status"],"deferred")
            self.assertEqual(lab._abstract()["status"],"deferred")
        self.assertEqual(lab.db.execute("SELECT height,family FROM categorical_clock").fetchone(),("0",0))
        self.assertEqual(m.db.execute("SELECT count(*) FROM theorem_record").fetchone()[0],0)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_finite_and_abstract_category_discovery(self):
        root = os.environ["MATHOS_MATHLIB_ROOT"]
        m = tm.TheoremMemory(":memory:",mathlib_root=root)
        other = tm.TheoremMemory(":memory:",mathlib_root=root)
        self.addCleanup(m.close)
        self.addCleanup(other.close)
        a,b = chain(1),chain(2)
        for data in (chain(0),a,b):
            rid = cat.admit(m,"category",[data])
            self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        f,h = constant(a,b,0),constant(a,b,1)
        n, = fc.discover_natural(a,b,f,h)
        rid = cat.admit(m,"natural",[a,b,f,h,n])
        self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        e, = fc.discover_equivalences(a,a)
        eq = cat.admit(m,"equivalence",[a,a,e])
        self.assertEqual(m.replay(eq)["evidence"]["status"],"kernel_checked")
        for dual in (False,True):
            subject, = cat.discover_discrete(b,[0,1],dual=dual)
            rid = cat.admit(m,"universal",subject)
            self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        for kind in abstract.KINDS:
            rid = abstract.admit(m,kind,1,0)
            self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        packet = list(portable.export_records(m,eq))
        goal = cat.goal("equivalence",[a,a,e])
        self.assertEqual(portable.import_records(other,packet,eq,goal,tm.MATHLIB_PROFILE)["id"],eq)
        bad = copy.deepcopy(a)
        bad["comp"][0][0] = None
        with self.assertRaises(tm.ReplayFailure):
            cat.admit(m,"category",[bad])
        wrong, = cat.discover_discrete(b,[])
        wrong[3] = 0
        with self.assertRaises(tm.ReplayFailure):
            cat.admit(m,"universal",wrong)


if __name__=="__main__":
    unittest.main()
