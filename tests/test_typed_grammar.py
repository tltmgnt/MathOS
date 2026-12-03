import os
import tempfile
import unittest
from pathlib import Path

from remetheon.memory.theorem_memory import TheoremMemory,INIT_PROFILE
from remetheon.memory.universal_ir import render
from mathos.research.typed_grammar import Grammar
from mathos.research.grammar_research import GrammarResearch,RuleBook


class GrammarTests(unittest.TestCase):
    def test_cost_layers_restart_and_types(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"grammar.sqlite"
            m=TheoremMemory(path)
            g=Grammar(m,"test",["Nat","Prop","Bool"])
            events=list(g.run(18))
            first={e["term"] for e in events if e["status"]=="generated"}
            self.assertTrue(any(e["status"]=="layer_complete" for e in events))
            m.close()
            m=TheoremMemory(path)
            g=Grammar(m,"test",["Nat","Prop","Bool"])
            later=list(g.run(80))
            self.assertFalse(first&{e["term"] for e in later if e["status"]=="generated"})
            x=g.add({"op":"var","index":0})
            p=g.add({"op":"var","index":1})
            b=g.add({"op":"var","index":2})
            self.assertIn("Nat",render(g.graph(g.add({"op":"nat_eq","args":[x,x]}))))
            self.assertIn("Bool",render(g.graph(g.add({"op":"bool_eq","args":[b,b]}))))
            self.assertIn("Prop",render(g.graph(g.add({"op":"arrow","args":[p,p]}))))
            with self.assertRaises(ValueError):
                g.add({"op":"add","args":[p,x]})
            with self.assertRaises(ValueError):
                g.graph(x)
            m.close()

    def test_deep_dag_and_corrupted_metadata(self):
        m=TheoremMemory(":memory:")
        g=Grammar(m,"deep",[])
        x=g.add({"op":"true"})
        for _ in range(220):
            x=g.add({"op":"not","args":[x]})
        self.assertEqual(g._checked(x)[0][x][:2],(221,"Prop"))
        self.assertEqual(render(g.graph(x)).count("¬"),220)
        with m.db:
            m.db.execute("UPDATE grammar_term SET weight=2 WHERE project=? AND id=?",(g.project,x))
        with self.assertRaises(ValueError):
            g.graph(x)
        m.close()

    def test_missing_backend_does_not_admit(self):
        with tempfile.TemporaryDirectory() as d:
            m=TheoremMemory(":memory:",lean=str(Path(d)/"missing-lean"))
            g=Grammar(m,"none",["Prop"])
            x=g.add({"op":"var","index":0})
            p=g.add({"op":"arrow","args":[x,x]})
            research=GrammarResearch(g)
            list(research.run(18))
            self.assertIsNone(research.status(p)["proof"])
            self.assertEqual(m.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
            m.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_kernel_rule_synthesis_and_application(self):
        m=TheoremMemory(":memory:",timeout=30)
        g=Grammar(m,"kernel",["Prop"])
        p=g.add({"op":"var","index":0})
        rule=g.add({"op":"arrow","args":[p,p]})
        r=GrammarResearch(g)
        # The first candidate is forall p : Prop, p (not assumed true).
        for _ in range(6):
            r.search_step()
            if r.status(rule)["status"]=="proved":
                break
        proof=r.status(rule)["proof"]
        self.assertIsNotNone(proof)
        book=RuleBook(m,profile=INIT_PROFILE)
        book.register(proof)
        t=g.add({"op":"true"})
        instance=g.add({"op":"arrow","args":[t,t]})
        truth=g.graph(t)
        premise=m.admit(truth,{"kind":"term","term":{"nodes":[{"op":"const","name":"True.intro"}],"root":0}})
        result=book.apply(proof,g.graph(instance),premise,truth)
        self.assertEqual(m.replay(result)["evidence"]["status"],"kernel_checked")
        f=g.add({"op":"false"})
        with self.assertRaises((ValueError,RuntimeError)):
            book.apply(proof,g.graph(instance),premise,g.graph(f))
        m.quarantine(proof,"withdraw")
        self.assertEqual(list(book.rules()),[])
        self.assertEqual(r.status(rule)["status"],"verification_deferred")
        m.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_closed_refutation_and_shrinking_equality(self):
        m=TheoremMemory(":memory:",timeout=30)
        g=Grammar(m,"refute",[])
        f=g.add({"op":"false"})
        research=GrammarResearch(g)
        for _ in range(24):
            research.search_step()
            if research.status(f)["status"]=="refuted":
                break
        self.assertEqual(research.status(f)["status"],"refuted")
        # Explicit proof for forall n, Nat.add n 0 = n.
        goal={"nodes":[{"op":"const","name":"Nat"},{"op":"var","binder":0},
                       {"op":"const","name":"Nat.add"},{"op":"nat","value":0},
                       {"op":"app","fn":2,"args":[1,3]},{"op":"eq","left":4,"right":1},
                       {"op":"forall","binder":0,"domain":0,"body":5}],"root":6}
        term={"nodes":[*goal["nodes"],{"op":"const","name":"Eq.refl"},
                       {"op":"app","fn":7,"args":[1]},
                       {"op":"lambda","binder":0,"domain":0,"body":8}],"root":9}
        rid=m.admit(goal,{"kind":"term","term":term})
        book=RuleBook(m,profile=INIT_PROFILE)
        book.register(rid)
        n=g.add({"op":"nat","value":17})
        z=g.add({"op":"nat","value":0})
        a=g.add({"op":"add","args":[n,z]})
        eq=g.add({"op":"nat_eq","args":[a,n]})
        out=book.simplify(rid,g.graph(eq))
        self.assertEqual(render(out["replacement"]),"(17 : Nat)")
        with self.assertRaises(ValueError):
            book.simplify(rid,g.graph(g.add({"op":"nat_eq","args":[n,a]})))
        m.close()


if __name__=="__main__":
    unittest.main()
