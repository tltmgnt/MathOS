import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory import kernel_invariant_theory as k
from remetheon.memory import kernel_composition as c
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import portable_theorems as portable
from remetheon.memory import theorem_memory as tm


def simulated(graph, **kwargs):
    return {**ml.contract(graph),"status":"kernel_checked"}


def abstract_recipe(name):
    return {"kind":"kernel_compose","rule":"abstract_algebra","name":name}


def probe_recipe(carrier,operation,law):
    return {"kind":"kernel_compose","rule":"algebraic_probe",
            "carrier":carrier,"operation":operation,"law":law}


class InvariantTheoryTests(unittest.TestCase):
    def test_mining_and_scope(self):
        goal = k.concrete_law("Nat","add","assoc")
        self.assertEqual(list(k.discover(goal)),[("Nat","add")])
        self.assertEqual(list(k.discover(k.abstract_invariant("commuting_translations"))),[])
        self.assertIn("Type 0",ml.contract(k.abstract_invariant("commuting_translations"))["goal"])
        specialized,target = k.invariant_target("Real","mul","idempotent_translation")
        self.assertIn("→",ml.contract(specialized)["goal"])
        self.assertIn("«Real»",ml.contract(target)["goal"])
        self.assertNotIn("→",ml.contract(target)["goal"])
        with self.assertRaises(ValueError):
            k.concrete_law("Nat","min","left_unit")
        with self.assertRaises(ValueError):
            k.operation("Nat","untrusted.symbol")

    def test_guard_subset_enumeration(self):
        sets = list(k.guard_sets())
        self.assertEqual(len(sets),8)
        self.assertEqual(sets[0],())
        name = "commuting_translations"
        recipe = {"kind":"kernel_compose","rule":"algebraic_guards",
                  "name":name,"laws":["assoc","comm","idem"]}
        goal = k.abstract_invariant(name,recipe["laws"])
        self.assertIn("h_assoc h_comm h_idem",c.translate(goal,recipe,[]))
        with self.assertRaises(ValueError):
            c.translate(k.abstract_invariant(name),recipe,[])
        with self.assertRaises(ValueError):
            k.abstract_invariant(name,["comm","assoc"])

    def test_exact_recipe_binding(self):
        name = "commuting_translations"
        goal = k.abstract_invariant(name)
        self.assertIn("congrArg",c.translate(goal,abstract_recipe(name),[]))
        with self.assertRaises(ValueError):
            c.translate(k.abstract_invariant("idempotent_translation"),abstract_recipe(name),[])
        probe = probe_recipe("Nat","add","assoc")
        self.assertIn("ring",c.translate(k.concrete_law("Nat","add","assoc"),probe,[]))
        with self.assertRaises(ValueError):
            c.translate(k.concrete_law("Int","add","assoc"),probe,[])
        self.assertIn("congrArg f hx",c.translate(k.abstract_homomorphism(),
                      abstract_recipe("homomorphism_idempotence"),[]))

    def test_restart_structures_invariants_and_dependency_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"invariants.sqlite"
            m = tm.TheoremMemory(":memory:",mathlib_root="unused")
            self.addCleanup(m.close)
            with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
                source = c.admit(m,k.concrete_law("Nat","add","assoc"),probe_recipe("Nat","add","assoc"))
                lab = k.InvariantLab(path,m)
                self.assertEqual(lab.seed(source),[("Nat","add")])
                self.assertEqual(lab._work()["name"],"homomorphism_idempotence")
                self.assertEqual(lab._work()["name"],"assoc")
                lab.close()
                lab = k.InvariantLab(path,m)
                try:
                    self.assertEqual(lab.result("Nat","add","law","assoc"),source)
                    # Exhaust the finite reviewed task grammar for this seed.
                    while lab._work() is not None:
                        pass
                    rid = lab.result("Nat","add","invariant","commuting_translations")
                    self.assertIsNotNone(rid)
                    item = m.replay(rid)
                    self.assertEqual(item["record"]["recipe"]["rule"],"apply")
                    self.assertIn(source,item["record"]["dependencies"])
                    self.assertIsNotNone(lab.result("Nat","add","structure","commutative_monoid"))
                    self.assertIsNotNone(lab.result("","","abstract","homomorphism_idempotence"))
                    self.assertEqual(lab.sufficient_guards("commuting_translations")[0][0],())  # simulated replay only
                    m.quarantine(source,"withdrawn")
                    with self.assertRaises((ValueError,tm.ReplayFailure)):
                        lab.result("Nat","add","invariant","commuting_translations")
                finally:
                    lab.close()

    def test_deferred_is_not_a_proof_or_exhausted_task(self):
        m = tm.TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(m.close)
        lab = k.InvariantLab(":memory:",m)
        self.addCleanup(lab.close)
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            self.assertEqual(lab._work()["status"],"pending")
        self.assertIsNone(lab.result("","","abstract","homomorphism_idempotence"))
        self.assertEqual(m.db.execute("SELECT count(*) FROM theorem_record").fetchone()[0],0)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_abstract_laws_structure_and_transfer(self):
        root = os.environ["MATHOS_MATHLIB_ROOT"]
        m = tm.TheoremMemory(":memory:",mathlib_root=root)
        other = tm.TheoremMemory(":memory:",mathlib_root=root)
        self.addCleanup(m.close)
        self.addCleanup(other.close)
        lab = k.InvariantLab(":memory:",m)
        self.addCleanup(lab.close)
        source = c.admit(m,k.concrete_law("Nat","add","assoc"),probe_recipe("Nat","add","assoc"))
        lab.seed(source)
        self.assertEqual(lab._work()["status"],"proved")  # homomorphism
        self.assertEqual(lab._work()["status"],"proved")  # associativity
        self.assertEqual(lab._work()["status"],"proved")  # commutativity
        rid = lab._prove("Nat","add","invariant","commuting_translations")
        goal = k.invariant_target("Nat","add","commuting_translations")[1]
        self.assertEqual(m.replay(rid)["evidence"]["id"],ml.contract(goal)["id"])
        packet = list(portable.export_records(m,rid))
        self.assertEqual(portable.import_records(other,packet,rid,goal,tm.MATHLIB_PROFILE)["id"],rid)
        structure = lab._prove("Nat","add","structure","commutative_semigroup")
        self.assertEqual(m.replay(structure)["evidence"]["status"],"kernel_checked")
        generic = c.admit(m,k.abstract_invariant("idempotent_translation"),abstract_recipe("idempotent_translation"))
        self.assertEqual(m.replay(generic)["evidence"]["status"],"kernel_checked")
        recipe = {"kind":"kernel_compose","rule":"algebraic_guards",
                  "name":"commuting_translations","laws":["assoc","comm","idem"]}
        goal = k.abstract_invariant(recipe["name"],recipe["laws"])
        guarded = c.admit(m,goal,recipe)
        self.assertEqual(m.replay(guarded)["evidence"]["status"],"kernel_checked")
        with self.assertRaises(tm.ReplayFailure):
            c.admit(m,k.concrete_law("Nat","add","idem"),probe_recipe("Nat","add","idem"))


if __name__=="__main__":
    unittest.main()
