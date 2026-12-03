import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory import autonomous_kernel_theory as t
from remetheon.memory import kernel_composition as c
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm
from remetheon.memory import portable_theorems as portable
from remetheon.memory.theory_discovery import generalize_scoped
from remetheon.memory.theorem_schema import alpha_equal


def nat(n):
    return {"nodes":[{"op":"nat","value":n}],"root":0}


def equality(n):
    return {"nodes":[{"op":"nat","value":n},{"op":"eq","left":0,"right":0}],"root":1}


def order(binder=0):
    return {"nodes":[{"op":"const","name":"Nat"},{"op":"var","binder":binder},
                     {"op":"var","binder":binder+1},{"op":"const","name":"LE.le"},
                     {"op":"app","fn":3,"args":[1,2]},
                     {"op":"forall","binder":binder+1,"domain":0,"body":4},
                     {"op":"forall","binder":binder,"domain":0,"body":5}],"root":6}


def record(graph,recipe):
    body={"version":"theorem-memory/v1","profile":tm.MATHLIB_PROFILE,
          "graph":graph,"recipe":recipe,"dependencies":tm._dependencies(recipe)}
    return {"id":tm._digest(body),"body":body}


def simulated(graph,**kwargs):
    return {**ml.contract(graph),"status":"kernel_checked"}


class AutonomousTheoryTests(unittest.TestCase):
    def test_alpha_fingerprint_and_specialization(self):
        graph=order()
        self.assertEqual(t.fingerprint(graph),t.fingerprint(order(42)))
        instance=t.instance(graph,[nat(1),nat(0)])
        self.assertNotEqual(t.fingerprint(instance),t.fingerprint(t.instance(graph,[nat(0),nat(1)])))
        self.assertEqual(t.predicate(graph)["nodes"][-1]["op"],"lambda")
        self.assertEqual(len(t.telescope(t.instance(graph,[nat(1)]))[0]),1)
        with self.assertRaises(ValueError):
            t.instance(graph,[nat(0)]*3)
        # A nested binder shadows an outer identifier. Its body must
        # still refer to the inner binder, not the closed replacement.
        g={"nodes":[{"op":"const","name":"Nat"},{"op":"var","binder":0},
                    {"op":"eq","left":1,"right":1},
                    {"op":"forall","binder":0,"domain":0,"body":2},
                    {"op":"forall","binder":0,"domain":0,"body":3}],"root":4}
        self.assertEqual(t.fingerprint(t.instance(g,[nat(5)])),
                         t.fingerprint({"nodes":g["nodes"],"root":3}))

    def test_numeric_shells_and_refinement(self):
        values,terms,total=t._sample(["Nat","Nat"],1,1)
        self.assertEqual(values,[1,0])
        self.assertEqual(total,4)
        self.assertEqual(terms,[nat(1),nat(0)])
        refined,=t.refinements(order(),values)
        self.assertEqual(len(t.telescope(refined)[0]),2)
        self.assertIn("→",ml.contract(refined)["goal"])
        self.assertEqual(list(t.refinements(order(),[0,0])),[])
        self.assertEqual(t._sample(["Real"],3,0)[0],[-3])

    def test_counterexample_recipe_exact_binding(self):
        graph=order()
        args=[nat(1),nat(0)]
        neg=t.negation(t.instance(graph,args))
        source=record(neg,{"kind":"strategy","strategy":"closed_numeric_refutation"})
        recipe={"kind":"kernel_compose","rule":"counterexample","source":source["id"],"terms":args}
        proof=c.translate(t.negation(graph),recipe,[source])
        self.assertIn("exact (fun hall => stored_proof_0 (hall",proof)
        self.assertNotIn("intro hall",proof)
        with self.assertRaises(ValueError):
            c.translate(t.negation(graph),{**recipe,"terms":[nat(0),nat(1)]},[source])
        with self.assertRaises(ValueError):
            c.translate(graph,recipe,[source])

    def test_autonomous_pair_frontier_restart_and_feedback(self):
        with tempfile.TemporaryDirectory() as directory:
            m=tm.TheoremMemory(":memory:",mathlib_root="unused")
            self.addCleanup(m.close)
            path=Path(directory)/"lab.sqlite"
            with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
                for n in (1,2):
                    m.admit(equality(n),{"kind":"strategy","strategy":"reflexivity"},profile=tm.MATHLIB_PROFILE)
                lab=t.TheoryLab(path,m)
                lab.seed_all()
                event=lab.step()
                self.assertEqual(event["status"],"conjecture_proposed")
                sig=event["candidate"]
                self.assertEqual(lab.result(sig)["status"],"pending")
                lab.close()
                lab=t.TheoryLab(path,m)
                try:
                    self.assertEqual(lab.step()["status"],"proved")
                    result=lab.result(sig)
                    self.assertEqual(result["status"],"proved")
                    self.assertEqual(lab.db.execute("SELECT count(*) FROM kernel_theory_member").fetchone()[0],3)
                    m.quarantine(result["proof"],"withdrawn")
                    with self.assertRaises(ValueError):
                        lab.result(sig)
                finally:
                    lab.close()

    def test_failed_numeric_probe_is_not_refutation(self):
        m=tm.TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(m.close)
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            with self.assertRaises(tm.ReplayFailure):
                t.refute(m,order(),[nat(1),nat(0)])
        self.assertEqual(m.db.execute("SELECT count(*) FROM theorem_record").fetchone()[0],0)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_generalization_refutation_and_repair(self):
        root=os.environ["MATHOS_MATHLIB_ROOT"]
        m=tm.TheoremMemory(":memory:",mathlib_root=root)
        other=tm.TheoremMemory(":memory:",mathlib_root=root)
        self.addCleanup(m.close)
        self.addCleanup(other.close)
        g=generalize_scoped(equality(1),equality(2),t.domain("Nat"),profile=tm.MATHLIB_PROFILE)["graph"]
        rid=c.admit(m,g,{"kind":"kernel_compose","rule":"derive","strategy":"simplify","premises":[]})
        self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        ref=t.refute(m,order(),[nat(1),nat(0)])
        self.assertEqual(m.replay(ref)["evidence"]["status"],"kernel_checked")
        packet=list(portable.export_records(m,ref))
        self.assertEqual(portable.import_records(other,packet,ref,t.negation(order()),tm.MATHLIB_PROFILE)["id"],ref)
        repair,=t.refinements(order(),[1,0])
        rid=c.admit(m,repair,{"kind":"kernel_compose","rule":"derive","strategy":"assumption","premises":[]})
        self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")


if __name__=="__main__":
    unittest.main()
