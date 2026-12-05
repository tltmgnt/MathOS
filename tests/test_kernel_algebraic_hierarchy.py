import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory import kernel_algebraic_hierarchy as h
from remetheon.memory import kernel_composition as c
from remetheon.memory import kernel_invariant_theory as k
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import portable_theorems as portable
from remetheon.memory import theorem_memory as tm


def simulated(graph,**kwargs):
    return {**ml.contract(graph),"status":"kernel_checked"}


def record(graph,recipe):
    body = {"version":"theorem-memory/v1","profile":tm.MATHLIB_PROFILE,
            "graph":graph,"recipe":recipe,"dependencies":tm._dependencies(recipe)}
    return {"id":tm._digest(body),"body":body}


def probe(kind,subject):
    return h.recipe("hierarchy_probe",probe=kind,subject=subject)


def generic(mode,a=0,b=0):
    return h.recipe("hierarchy_generic",mode=mode,levels=[a,b])


def countermodel(name,laws):
    return h.recipe("hierarchy_countermodel",name=name,laws=laws)


def admit_probe(memory,kind,subject):
    return c.admit(memory,h.probe_goal(kind,subject),probe(kind,subject))


def admit_profile(memory,carrier,name):
    ids = [admit_profile(memory,carrier,p) for p in h.PARENTS[name]]
    ids += [admit_probe(memory,"law",[carrier,law]) for law in h.LOCAL_LAWS[name]]
    return c.admit(memory,h.profile_goal(carrier,name),
                   h.recipe("hierarchy_bundle",bundle="profile",subject=[carrier,name],arguments=ids))


class AlgebraicHierarchyTests(unittest.TestCase):
    def test_structure_grammar_and_maps(self):
        self.assertIn("«Inv».«inv»",ml.contract(h.concrete_law("Real","mul_inverse"))["goal"])
        self.assertIn("¬",ml.contract(h.concrete_law("Real","nontrivial"))["goal"])
        self.assertEqual(len(h.profile_parts("Int","commutative_ring")),2)
        self.assertEqual(len(h.profile_parts("Real","regular_module")),5)
        self.assertIn("«Int».«cast»",ml.contract(h.mapping("Int","Real","int_cast"))["goal"])
        self.assertEqual(h.map_profiles("Int","Int","negation"),["additive_iso"])
        with self.assertRaises(ValueError):
            h.profile_goal("Nat","field")
        with self.assertRaises(ValueError):
            h.map_goal("Int","Int","negation","semiring_hom")
        with self.assertRaises(ValueError):
            h.mapping("Real","Int","int_cast")

    def test_exact_generic_and_probe_goals(self):
        for mode in h.MODES:
            goal = h.abstract_distributivity(mode,1,2)
            rendered = ml.contract(goal)["goal"]
            self.assertIn("Type 1",rendered)
            self.assertIn("Type 2",rendered)
            self.assertIn("simpa",c.translate(goal,generic(mode,1,2),[]))
            with self.assertRaises(ValueError):
                c.translate(goal,generic(mode,0,2),[])
        goal = h.concrete_law("Nat","left_distrib")
        with self.assertRaises(ValueError):
            c.translate(goal,probe("law",["Int","left_distrib"]),[])
        with self.assertRaises(ValueError):
            h.abstract_distributivity("image",-1,0)
        _,terms,specialized,target = h.image_specialization("Nat","Int","nat_cast")
        self.assertEqual(len(terms),7)
        self.assertIn("«Int»",ml.contract(target)["goal"])
        self.assertIn("→",ml.contract(specialized)["goal"])

    def test_exact_bundle_and_forgetful_projection(self):
        carrier,name = "Int","commutative_ring"
        parts = h.profile_parts(carrier,name)
        records = [record(graph,h.recipe("hierarchy_bundle",bundle="profile",
                    subject=[carrier,parent],arguments=["0"*64]*len(h.profile_parts(carrier,parent))))
                   for graph,parent in zip(parts,h.PARENTS[name])]
        # Exercise the local exact target binding without inventing kernel evidence.
        ids = [r["id"] for r in records]
        names = dict(zip(ids,["s0","s1"]))
        bodies = {r["id"]:r["body"] for r in records}
        goal = h.profile_goal(carrier,name)
        self.assertIn("And.intro s0 s1",h.bundle_proof(goal,"profile",[carrier,name],ids,names,bodies))
        with self.assertRaises(ValueError):
            h.bundle_proof(goal,"profile",[carrier,name],ids[::-1],names,bodies)
        body = {"graph":goal}
        self.assertEqual(h.forget_proof(parts[0],carrier,name,"commutative_semiring","src",
                         {"src":"s"},{"src":body}),"exact s.1")
        with self.assertRaises(ValueError):
            h.forget_proof(parts[0],carrier,name,"additive_group","src",{"src":"s"},{"src":body})

    def test_countermodel_grammar(self):
        for name,required in k.INVARIANTS.items():
            for laws in k.guard_sets():
                if set(required).issubset(laws):
                    with self.assertRaises(ValueError):
                        h.countermodel_goal(name,list(laws))
                else:
                    goal = h.countermodel_goal(name,list(laws))
                    self.assertIn("decide",c.translate(goal,countermodel(name,list(laws)),[]))
                    with self.assertRaises(ValueError):
                        c.translate(k.abstract_invariant(name,list(laws)),countermodel(name,list(laws)),[])

    def test_durable_frontier_image_and_quarantine(self):
        with tempfile.TemporaryDirectory() as directory:
            m = tm.TheoremMemory(":memory:",mathlib_root="unused")
            self.addCleanup(m.close)
            path = Path(directory)/"hierarchy.sqlite"
            with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
                source = admit_probe(m,"law",["Nat","left_distrib"])
                lab = h.HierarchyLab(path,m)
                self.assertEqual(lab.seed(source),["Nat"])
                self.assertEqual(lab._work()["subject"],["image",0,0])
                lab.close()
                lab = h.HierarchyLab(path,m)
                try:
                    self.assertIsNotNone(lab.result("generic",["image",0,0]))
                    while lab._work() is not None:
                        pass
                    subject = ["Nat","Int","nat_cast"]
                    rid = lab.result("image",subject)
                    self.assertIsNotNone(rid)
                    self.assertIsNotNone(lab.result("profile",["Nat","commutative_semiring"]))
                    self.assertIsNotNone(lab.result("map",subject+["semiring_hom"]))
                    self.assertEqual(set(lab.necessary_guards("commuting_translations")),{"assoc","comm"})
                    self.assertIn(source,m.replay(rid)["record"]["dependencies"])
                    m.quarantine(source,"withdrawn")
                    with self.assertRaises((ValueError,tm.ReplayFailure)):
                        lab.result("image",subject)
                finally:
                    lab.close()

    def test_deferred_is_pending(self):
        m = tm.TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(m.close)
        lab = h.HierarchyLab(":memory:",m)
        self.addCleanup(lab.close)
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            event = lab._work()
            self.assertEqual(event["status"],"pending")
        self.assertIsNone(lab.result("generic",["image",0,0]))
        self.assertEqual(m.db.execute("SELECT count(*) FROM theorem_record").fetchone()[0],0)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_profiles_morphism_and_countermodels(self):
        root = os.environ["MATHOS_MATHLIB_ROOT"]
        m = tm.TheoremMemory(":memory:",mathlib_root=root)
        other = tm.TheoremMemory(":memory:",mathlib_root=root)
        self.addCleanup(m.close)
        self.addCleanup(other.close)
        for mode in h.MODES:
            g = h.abstract_distributivity(mode,1,0)
            rid = c.admit(m,g,generic(mode,1,0))
            self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        for name,required in k.INVARIANTS.items():
            for removed in required:
                laws = [law for law in k.GUARD_LAWS if law!=removed]
                goal = h.countermodel_goal(name,laws)
                rid = c.admit(m,goal,countermodel(name,laws))
                self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        group = admit_profile(m,"Int","additive_group")
        self.assertEqual(m.replay(group)["evidence"]["status"],"kernel_checked")
        for law in ("mul_inverse","nontrivial"):
            rid = admit_probe(m,"law",["Real",law])
            self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        for law in ("add","left_inverse"):
            rid = admit_probe(m,"map_law",["Int","Int","negation",law])
            self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        subject = ["Nat","Int","nat_cast"]
        goal,terms,specialized,target = h.image_specialization(*subject)
        gen = c.admit(m,goal,generic("image"))
        inst = c.admit(m,specialized,h.recipe("specialize",function=gen,terms=terms))
        premises = [admit_probe(m,"map_law",subject+[law]) for law in ("add","mul")]
        premises.append(admit_probe(m,"law",["Nat","left_distrib"]))
        rid = c.admit(m,target,h.recipe("apply",function=inst,arguments=premises))
        self.assertEqual(m.replay(rid)["evidence"]["id"],ml.contract(target)["id"])
        packet = list(portable.export_records(m,rid))
        self.assertEqual(portable.import_records(other,packet,rid,target,tm.MATHLIB_PROFILE)["id"],rid)
        with self.assertRaises(tm.ReplayFailure):
            admit_probe(m,"map_law",["Int","Int","negation","one"])


if __name__=="__main__":
    unittest.main()
