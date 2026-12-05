import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from remetheon.memory.theory_discovery import TheoryDiscovery, generalize_scoped, pattern_term
from remetheon.memory.theorem_schema import alpha_equal, match_schema, reflexive_schema_term
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation


def graph(*nodes):
    return {"nodes":list(nodes),"root":len(nodes)-1}


TYPE = graph({"op":"type","level":0})
NAT = graph({"op":"const","name":"Nat"})


def family(name,binder):
    return graph({"op":"const","name":name},{"op":"var","binder":binder},
                 {"op":"eq","left":1,"right":1},
                 {"op":"forall","binder":binder,"domain":0,"body":2})


def instance(n):
    return graph({"op":"nat","value":n},{"op":"eq","left":0,"right":0})


def simulated_check(goal, **kwargs):
    return {**obligation(goal),"status":"kernel_checked"}


class TheoryTests(unittest.TestCase):
    def test_type_lifting_and_partial_specialization(self):
        a,b = family("Nat",7),family("Int",9)
        result = generalize_scoped(a,b,TYPE)
        self.assertEqual(result["status"],"conjecture")
        self.assertEqual(result["instances"][0],[NAT])
        self.assertEqual(match_schema(result["graph"],a),[NAT])
        self.assertEqual(match_schema(result["graph"],b),
                         [graph({"op":"const","name":"Int"})])
        self.assertIn("Type 0",obligation(result["graph"])["goal"])

    def test_scope_disagreement_rejected(self):
        a=family("Nat",7)
        b=graph({"op":"const","name":"Nat"},{"op":"var","binder":9},
                {"op":"nat","value":0},{"op":"eq","left":1,"right":2},
                {"op":"forall","binder":9,"domain":0,"body":3})
        with self.assertRaises(ValueError):
            generalize_scoped(a,b,NAT)

    def test_durable_hierarchy_and_quarantine(self):
        with tempfile.TemporaryDirectory() as d, patch(
                "remetheon.memory.general_theorem.check",side_effect=simulated_check):
            path=Path(d)/"theory.sqlite"
            mem=TheoremMemory(path)
            theory=TheoryDiscovery(mem,"test")
            for g in (family("Nat",7),family("Int",9)):
                theory.add(mem.admit(g,{"kind":"term","term":reflexive_schema_term(g)}))
            theory.add_domain(TYPE)
            self.assertEqual(list(theory.run(work_budget=0))[-1]["reason"],"work budget")
            mem.close()
            mem=TheoremMemory(path)
            theory=TheoryDiscovery(mem,"test")
            event=theory.step()
            self.assertEqual(event["status"],"generalized")
            edges=list(theory.edges())
            self.assertEqual(len(edges),2)
            self.assertTrue(all(e["schema"]==event["schema"] for e in edges))
            self.assertEqual(mem.replay(event["schema"])["record"]["dependencies"],[])
            mem.quarantine(event["schema"],"withdrawn")
            self.assertEqual(list(theory.edges()),[])
            mem.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_actual_recursive_theory_lift(self):
        mem=TheoremMemory(":memory:")
        theory=TheoryDiscovery(mem,"two levels")
        for g in (instance(2),instance(7)):
            theory.add(mem.admit(g,{"kind":"term","term":reflexive_schema_term(g)}))
        theory.add_domain(NAT)
        first=theory.step()
        self.assertEqual(first["status"],"generalized",first)
        nat_family=mem.replay(first["schema"])["record"]["graph"]
        self.assertTrue(alpha_equal(nat_family,family("Nat",19)))
        upper=TheoryDiscovery(mem,"type lift")
        upper.add(first["schema"])
        g=family("Int",9)
        upper.add(mem.admit(g,{"kind":"term","term":reflexive_schema_term(g)}))
        upper.add_domain(TYPE)
        second=upper.step()
        self.assertEqual(second["status"],"generalized",second)
        self.assertEqual(len(list(upper.edges())),2)
        universal=mem.replay(second["schema"])["record"]["graph"]
        goal=family("Bool",123)
        args=match_schema(universal,goal)
        rid=mem.specialize(goal,second["schema"],args)
        self.assertEqual(mem.replay(rid)["evidence"]["id"],obligation(goal)["id"])
        mem.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_actual_propositional_pattern(self):
        mem=TheoremMemory(":memory:")
        theory=TheoryDiscovery(mem,"identity implication")
        for name in ("True","False"):
            g=graph({"op":"const","name":name},{"op":"arrow","left":0,"right":0})
            theory.add(mem.admit(g,{"kind":"term","term":pattern_term(g)}))
        theory.add_domain(graph({"op":"prop"}))
        result=theory.step()
        self.assertEqual(result["status"],"generalized",result)
        self.assertEqual(len(list(theory.edges())),2)
        mem.close()


if __name__=="__main__":
    unittest.main()
