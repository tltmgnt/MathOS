import copy
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory import kernel_composition as c
from remetheon.memory import kernel_conjecture_agenda as a
from remetheon.memory import kernel_algebraic as ka
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm
from remetheon.memory import portable_theorems as portable
from mathos.research import semialgebraic_certificates as s
from fractions import Fraction as Q


def t(power,coefficient=1):
    return {"powers":[power],"coefficient":str(coefficient)}


def generated():
    cert=s.certificate(1,[],[],[t(2)],
                       [{"constraints":[],"monomials":[[1]],"gram":[[1]]}],[])
    return ka.translate(cert)[0],{"kind":"preordering","certificate":cert}


def true():
    return {"nodes":[{"op":"const","name":"True"}],"root":0}


def combine(left,right,op="and"):
    nodes=[]
    i=tm._append(nodes,left)
    j=tm._append(nodes,right)
    nodes.append({"op":op,"left":i,"right":j})
    return {"nodes":nodes,"root":len(nodes)-1}


def record(graph,recipe):
    body={"version":"theorem-memory/v1","profile":tm.MATHLIB_PROFILE,
          "graph":graph,"recipe":recipe,"dependencies":tm._dependencies(recipe)}
    return {"id":tm._digest(body),"body":body}


def compose(rule,**kw):
    return {"kind":"kernel_compose","rule":rule,**kw}


def simulated(graph,**kwargs):
    return {**ml.contract(graph),"status":"kernel_checked"}


class KernelCompositionTests(unittest.TestCase):
    def test_generated_dag_and_shared_dependency(self):
        g,r=generated()
        base=record(g,r)
        both=combine(g,g)
        pair=record(both,compose("construct",constructor="and",arguments=[base["id"]]*2))
        target=c.projection(both,["left"])[0]
        recipe=compose("project",source=pair["id"],path=["left"])
        proof=c.translate(target,recipe,[base,pair])
        self.assertEqual(proof.count("have stored_proof_0 :"),1)
        self.assertIn("And.intro stored_proof_0 stored_proof_0",proof)
        self.assertIn("exact (stored_proof_1).1",proof)
        for records in ([pair,base],[pair],[base,pair,base]):
            with self.assertRaises(ValueError):
                c.translate(target,recipe,records)
        with self.assertRaises(ValueError):
            c.translate(true(),recipe,[base,pair])
        forged=copy.deepcopy(base)
        forged["body"]["graph"]=true()
        with self.assertRaises(ValueError):
            c.translate(target,recipe,[forged,pair])

    def test_projection_preserves_binders_and_hypotheses(self):
        G=ka._Graph(1)
        x=G.node("eq",left=G.x[0],right=G.x[0])
        iff=G.node("iff",left=x,right=x)
        body=G.node("and",left=x,right=iff)
        root=G.node("arrow",left=x,right=body)
        graph=G.finish(root)
        paths=dict((tuple(path),g) for path,g in c.projections(graph))
        self.assertEqual(set(paths),{("left",),("right",),("right","mp"),("right","mpr")})
        target,n,selectors=c.projection(graph,["right","mp"])
        self.assertEqual(n,2)
        self.assertEqual(selectors,["2","mp"])
        self.assertEqual(target,paths["right","mp"])
        base=record(graph,{"kind":"strategy","strategy":"simplify"})
        proof=c.translate(target,compose("project",source=base["id"],path=["right","mp"]),[base])
        self.assertIn("intro proj_arg0 proj_arg1",proof)
        self.assertIn("(stored_proof_0 proj_arg0 proj_arg1).2.mp",proof)
        with self.assertRaises(ValueError):
            c.projection(graph,["right","mp","left"])

    def test_memory_dependency_quarantine_and_portable(self):
        g,r=generated()
        with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
            m=tm.TheoremMemory(":memory:",mathlib_root="unused")
            other=tm.TheoremMemory(":memory:",mathlib_root="unused")
            self.addCleanup(m.close)
            self.addCleanup(other.close)
            base=m.admit(g,r,profile=tm.MATHLIB_PROFILE)
            self.assertIsNone(m.replay(base)["term"])
            both=combine(g,g)
            pair=c.admit(m,both,compose("construct",constructor="and",arguments=[base,base]))
            extracted=list(c.extract(m,pair))
            self.assertEqual(len(extracted),2)
            self.assertTrue(all(x["status"]=="kernel_checked" for x in extracted))
            leaf=extracted[0]
            records=list(portable.export_records(m,leaf["id"]))
            self.assertEqual(len(records),3)
            self.assertEqual(portable.import_records(other,records,leaf["id"],leaf["graph"],tm.MATHLIB_PROFILE)["id"],leaf["id"])
            other.quarantine(base,"withdrawn")
            with self.assertRaises(ValueError):
                other.replay(leaf["id"])

    def test_agenda_cursor_and_deferred(self):
        n=4
        cursor=a._initial()
        seen=[]
        while cursor is not None:
            seen.append((tuple(cursor["indices"]),cursor["tactic"]))
            cursor=a._advance(n,cursor)
        self.assertEqual(len(seen),2**n*len(c.TACTICS))
        self.assertEqual(len(set(seen)),len(seen))
        with tempfile.TemporaryDirectory() as directory:
            m=tm.TheoremMemory(":memory:",mathlib_root="unused")
            self.addCleanup(m.close)
            path=Path(directory)/"agenda.sqlite"
            agenda=a.ConjectureAgenda(path,m)
            rid=agenda.add(true())
            with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"rejected"}):
                self.assertEqual(agenda.step(rid)["status"],"rejected")
            agenda.close()
            agenda=a.ConjectureAgenda(path,m)
            try:
                self.assertEqual(agenda._load(rid)[1]["tactic"],1)
                with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
                    self.assertEqual(agenda.step(rid)["status"],"deferred")
                self.assertEqual(agenda._load(rid)[1]["tactic"],1)
                with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
                    self.assertEqual(agenda.step(rid)["status"],"kernel_checked")
                    self.assertEqual(agenda.result(rid)["evidence"]["status"],"kernel_checked")
            finally:
                agenda.close()

    def test_failed_admission(self):
        m=tm.TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(m.close)
        r=compose("derive",strategy="propositional",premises=[])
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"rejected"}):
            with self.assertRaises(tm.ReplayFailure):
                c.admit(m,true(),r)
        self.assertEqual(list(m.exact_candidates(true(),profile=tm.MATHLIB_PROFILE)),[])

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_generated_composition_and_portable_replay(self):
        root=os.environ["MATHOS_MATHLIB_ROOT"]
        m=tm.TheoremMemory(":memory:",mathlib_root=root)
        other=tm.TheoremMemory(":memory:",mathlib_root=root)
        self.addCleanup(m.close)
        self.addCleanup(other.close)
        g,r=generated()
        base=m.admit(g,r,profile=tm.MATHLIB_PROFILE)
        both=combine(g,true())
        trivial=m.admit(true(),{"kind":"term","term":{"nodes":[{"op":"const","name":"True.intro"}],"root":0}},profile=tm.MATHLIB_PROFILE)
        pair=c.admit(m,both,compose("construct",constructor="and",arguments=[base,trivial]))
        target=c.projection(both,["left"])[0]
        extracted=c.admit(m,target,compose("project",source=pair,path=["left"]))
        G=ka._Graph(0)
        two=G.num(Q(2))
        term={"nodes":G.nodes,"root":two}
        val=G.app("HMul.hMul",G.num(Q(1)),G.app("HPow.hPow",two,G.nat(2)))
        val=G.app("HAdd.hAdd",G.num(Q(0)),val)
        zero=G.num(Q(0))
        target=G.finish(G.app("LE.le",zero,val))
        leaf=c.admit(m,target,compose("specialize",function=extracted,terms=[term]))
        self.assertEqual(m.replay(leaf)["evidence"]["status"],"kernel_checked")
        packet=list(portable.export_records(m,leaf))
        self.assertEqual(portable.import_records(other,packet,leaf,target,tm.MATHLIB_PROFILE)["evidence"]["status"],"kernel_checked")


if __name__=="__main__":
    unittest.main()
