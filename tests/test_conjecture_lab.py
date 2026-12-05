import json
import os
import tempfile
import unittest
from itertools import islice
from pathlib import Path

from remetheon.memory.theorem_memory import TheoremMemory, INIT_PROFILE
from remetheon.memory.universal_ir import render
from mathos.research import nat_conjectures as nat
from mathos.research.conjecture_lab import ConjectureLab,screen,implication,generalize_verified


U=nat.universe(2,[
    {"op":"var","index":0},{"op":"var","index":1},
    {"op":"nat","value":0},{"op":"nat","value":1},
    {"op":"mul","left":0,"right":1},
    {"op":"add","left":0,"right":1},
    {"op":"add","left":0,"right":1},
])
BAD=nat.law(U,["le",4,1])
GOOD=nat.law(U,["eq",5,6])
GUARDED=nat.law(U,["le",4,1],[["le",0,3]])
SAMPLES=[[0,2],[1,2],[2,2]]


class ConjectureTests(unittest.TestCase):
    def test_exact_samples_and_guard_generation(self):
        self.assertEqual(nat.values(U,[2,3]),[2,3,0,1,6,5,5])
        self.assertEqual(nat.observe(U,BAD,[2,2]),{"applicable":True,"conclusion":False})
        self.assertEqual(nat.observe(U,GUARDED,[2,2]),{"applicable":False,"conclusion":False})
        self.assertIn(GUARDED,list(nat.refinements(U,BAD,SAMPLES)))
        self.assertIn(BAD,list(nat.proposals(U,SAMPLES)))
        self.assertNotIn(BAD,list(nat.refinements(U,BAD,SAMPLES)))
        self.assertEqual(len(list(islice(nat.assignments(2),30))),30)
        self.assertEqual(list(nat.assignments(0)),[[]])

    def test_exact_translation_and_validation(self):
        g=nat.graph(U,GUARDED)
        self.assertIn("∀",render(g))
        self.assertIn("→",render(g))
        closed=nat.graph(U,BAD,assignment=[2,2],negate=True)
        self.assertIn("¬",render(closed))
        self.assertNotIn("∀",render(closed))
        self.assertIn("→",render(implication(g,nat.graph(U,GOOD))))
        with self.assertRaises(ValueError):
            nat.universe(1,[{"op":"add","left":0,"right":0}])
        with self.assertRaises(ValueError):
            nat.law(U,["eq",0,1],[["eq",1,0]])
        with self.assertRaises(ValueError):
            nat.values(U,[0.0,1])

    def test_restart_deduplication_and_no_backend(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"lab.sqlite"
            m=TheoremMemory(path,lean=str(Path(d)/"missing-lean"))
            lab=ConjectureLab(m,"demo",U)
            a=list(lab.sample_more(12))
            rid=lab.propose(BAD)
            self.assertEqual(lab.propose(BAD),rid)
            lab.add_sample([2,2])
            self.assertEqual(lab.step()["status"],"deferred")
            self.assertIsNone(lab.status(rid)["proof"])
            m.close()
            m=TheoremMemory(path,lean=str(Path(d)/"missing-lean"))
            lab=ConjectureLab(m,"demo",U)
            b=list(lab.sample_more(12))
            self.assertFalse(set(map(tuple,a))&set(map(tuple,b)))
            self.assertEqual(lab.status(rid)["status"],"deferred")
            with self.assertRaises(ValueError):
                list(lab.expand(rid))
            lab.retry(rid)
            self.assertEqual(lab.status(rid)["status"],"queued")
            m.close()

    def test_large_universe_and_assignments(self):
        nodes=[{"op":"var","index":0}]
        for i in range(1,250):
            nodes.append({"op":"add","left":i-1,"right":0})
        u=nat.universe(1,nodes)
        self.assertEqual(nat.values(u,[10**50])[-1],250*10**50)
        self.assertEqual(len(list(islice(nat.relations(u),1000))),1000)

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_kernel_counterinstance_refinement_and_proof(self):
        m=TheoremMemory(":memory:",timeout=30)
        lab=ConjectureLab(m,"kernel",U)
        for a in SAMPLES:
            lab.add_sample(a)
        rid=lab.propose(BAD)
        event=lab.step()
        self.assertEqual(event["status"],"counterinstance_checked",event)
        self.assertEqual(lab.status(rid)["witness"],[2,2])
        children=list(lab.expand(rid))
        self.assertIn(lab.propose(GUARDED),children)
        self.assertTrue(all(lab.status(c)["status"]=="queued" for c in children))
        # Isolate the reflexive law from the larger refinement frontier.
        second=ConjectureLab(m,"proof",U)
        proof_id=second.propose(GOOD)
        list(second.run(work_budget=20))
        self.assertEqual(second.status(proof_id)["status"],"proved")
        self.assertEqual(screen(m,nat.graph(U,GOOD))["status"],"known_alpha")
        m.quarantine(event["proof"],"withdraw")
        self.assertEqual(lab.status(rid)["status"],"verification_deferred")
        with self.assertRaises(ValueError):
            list(lab.expand(rid))
        m.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_generalization_from_replayed_examples(self):
        m=TheoremMemory(":memory:",timeout=30)
        def eq(n):
            return {"nodes":[{"op":"nat","value":n},{"op":"eq","left":0,"right":0}],"root":1}
        left=m.admit(eq(2),{"kind":"strategy","strategy":"reflexivity"})
        right=m.admit(eq(7),{"kind":"strategy","strategy":"reflexivity"})
        domain={"nodes":[{"op":"const","name":"Nat"}],"root":0}
        c=generalize_verified(m,left,right,domain)
        self.assertEqual(c["status"],"conjecture")
        self.assertIn("∀",render(c["graph"]))
        proof=m.admit(c["graph"],{"kind":"strategy","strategy":"intro_reflexivity"})
        self.assertEqual(m.replay(proof)["evidence"]["status"],"kernel_checked")
        m.close()


if __name__=="__main__":
    unittest.main()
