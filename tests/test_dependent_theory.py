import json
import os
import tempfile
import unittest
from pathlib import Path

from remetheon.memory.theorem_memory import TheoremMemory,ReplayFailure,INIT_PROFILE
from remetheon.memory.universal_ir import render
from remetheon.memory.portable_theorems import export_records,import_records
from mathos.research.dependent_theory import (
    DefinitionLibrary,typed_witness,inhabitants,contextual_equality,equality_chain,
)


def graph(*nodes):
    return {"nodes":list(nodes),"root":len(nodes)-1}


NAT=graph({"op":"const","name":"Nat"})
BOOL=graph({"op":"const","name":"Bool"})
IDENTITY_TYPE=graph({"op":"const","name":"Nat"},
                    {"op":"forall","binder":0,"domain":0,"body":0})
DEPENDENT_TYPE=graph(
    {"op":"const","name":"Nat"},{"op":"var","binder":0},
    {"op":"const","name":"Nat.succ"},{"op":"app","fn":2,"args":[1]},
    {"op":"const","name":"Fin"},{"op":"app","fn":4,"args":[3]},
    {"op":"forall","binder":0,"domain":0,"body":5})
CONTEXT=graph({"op":"const","name":"Nat"},{"op":"var","binder":0},
              {"op":"const","name":"Nat.succ"},{"op":"app","fn":2,"args":[1]},
              {"op":"lambda","binder":0,"domain":0,"body":3})


def num(n):
    return graph({"op":"nat","value":n})


def refl(memory,n):
    g=graph({"op":"nat","value":n},{"op":"eq","left":0,"right":0})
    p=graph({"op":"const","name":"Eq.refl"},{"op":"nat","value":n},
            {"op":"app","fn":0,"args":[1]})
    return memory.admit(g,{"kind":"term","term":p})


class DependentTheoryTests(unittest.TestCase):
    def test_dependent_templates_and_witnesses(self):
        terms=list(inhabitants(DEPENDENT_TYPE))
        self.assertTrue(any("Fin" in render(t) and "zero_lt_succ" in render(t) for t in terms))
        for term in terms:
            g,p=typed_witness(DEPENDENT_TYPE,term)
            self.assertIn("=",render(g))
            self.assertIn("refl",render(p))
        self.assertEqual(len(list(inhabitants(IDENTITY_TYPE))),6)
        with self.assertRaises(ValueError):
            typed_witness(NAT,graph({"op":"var","binder":9}))

    def test_unavailable_never_defines(self):
        with tempfile.TemporaryDirectory() as d:
            m=TheoremMemory(":memory:",lean=str(Path(d)/"missing-lean"))
            lib=DefinitionLibrary(m)
            events=list(lib.synthesize("candidate",DEPENDENT_TYPE))
            self.assertEqual(events[-1]["status"],"deferred")
            self.assertEqual(m.db.execute("SELECT COUNT(*) FROM mathematical_definition").fetchone()[0],0)
            m.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_dependent_definition_and_restart(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"theory.sqlite"
            m=TheoremMemory(path,timeout=30)
            lib=DefinitionLibrary(m)
            events=list(lib.synthesize("zeroIndex",DEPENDENT_TYPE))
            self.assertEqual(events[-1]["status"],"defined",events)
            did=events[-1]["id"]
            witness=lib.replay(did)["proof"]
            term=lib.apply(did,[num(4)])
            fin5=graph({"op":"const","name":"Fin"},{"op":"nat","value":5},
                       {"op":"app","fn":0,"args":[1]})
            check=lib.define("indexAt4",fin5,term)
            self.assertEqual(lib.replay(check)["definition"]["type"],fin5)
            with self.assertRaises(ReplayFailure):
                lib.define("badType",BOOL,num(4))
            m.close()
            m=TheoremMemory(path,timeout=30)
            lib=DefinitionLibrary(m)
            self.assertEqual(lib.replay(did)["proof"],witness)
            m.quarantine(witness,"withdraw")
            with self.assertRaises(ValueError):
                lib.expression(did)
            # Already checked inline expansions are independent theorems.
            self.assertEqual(lib.replay(check)["definition"]["type"],fin5)
            m.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_contextual_equality_and_portable_chain(self):
        m=TheoremMemory(":memory:",timeout=30)
        g=graph({"op":"const","name":"Nat.add"},{"op":"nat","value":2},
                {"op":"nat","value":0},{"op":"app","fn":0,"args":[1,2]},
                {"op":"eq","left":3,"right":1})
        p=graph({"op":"const","name":"Eq.refl"},{"op":"nat","value":2},
                {"op":"app","fn":0,"args":[1]})
        first=m.admit(g,{"kind":"term","term":p})
        lifted=contextual_equality(m,first,CONTEXT)
        item=m.replay(lifted)
        self.assertEqual(item["record"]["dependencies"],[first])
        chain=equality_chain(m,[lifted,refl(m,3)])
        target=m.replay(chain)["record"]["graph"]
        records=json.loads(json.dumps(list(export_records(m,chain))))
        receiver=TheoremMemory(":memory:",timeout=30)
        import_records(receiver,records,chain,target,INIT_PROFILE)
        self.assertEqual(receiver.replay(chain)["evidence"]["status"],"kernel_checked")
        with self.assertRaises(ReplayFailure):
            equality_chain(m,[lifted,refl(m,4)])
        with self.assertRaises(ReplayFailure):
            contextual_equality(m,first,num(5))
        m.quarantine(first,"withdraw dependency")
        with self.assertRaises(ValueError):
            m.replay(chain)
        self.assertEqual(receiver.replay(chain)["evidence"]["status"],"kernel_checked")
        receiver.close()
        m.close()


if __name__=="__main__":
    unittest.main()
