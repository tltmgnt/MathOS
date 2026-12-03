import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory import autonomous_kernel_theory as t
from remetheon.memory import kernel_composition as c
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import portable_theorems as portable
from remetheon.memory import semantic_kernel_theory as s
from remetheon.memory import theorem_memory as tm


def schema(domain="Nat", relation="eq", binder=0):
    nodes = [{"op":"const","name":domain},{"op":"var","binder":binder}]
    if relation == "eq":
        nodes.append({"op":"eq","left":1,"right":1})
    elif relation == "le":
        nodes.extend([{"op":"const","name":"LE.le"},{"op":"app","fn":2,"args":[1,1]}])
    elif relation == "false":
        nodes.append({"op":"const","name":"False"})
    else:
        raise ValueError("unknown test relation")
    nodes.append({"op":"forall","binder":binder,"domain":0,"body":len(nodes)-1})
    return {"nodes":nodes,"root":len(nodes)-1}


def record(graph, recipe):
    body = {"version":"theorem-memory/v1","profile":tm.MATHLIB_PROFILE,
            "graph":graph,"recipe":recipe,"dependencies":tm._dependencies(recipe)}
    return {"id":tm._digest(body),"body":body}


def simulated(graph, **kwargs):
    return {**ml.contract(graph),"status":"kernel_checked"}


def seed(memory, graph):
    return memory.admit(graph,{"kind":"strategy","strategy":"intro_reflexivity"},
                        profile=tm.MATHLIB_PROFILE)


def bridge_recipe():
    return {"kind":"kernel_compose","rule":"derive","strategy":"simplify","premises":[]}


class SemanticTheoryTests(unittest.TestCase):
    def test_bridge_alpha_scope_and_directed_cast(self):
        a,b = schema("Int"),schema("Nat","le")
        graph = s.bridge(a,b)
        self.assertEqual(t.fingerprint(graph),
                         t.fingerprint(s.bridge(schema("Int",binder=12),schema("Nat","le",42))))
        self.assertIn("«cast»", ml.contract(graph)["goal"])
        with self.assertRaises(ValueError):
            s.bridge(b,a)
        pulled, = [v for v in s.variants(a) if s._signature(v)[0] == [t.domain("Nat")]]
        self.assertIn("«cast»", ml.contract(pulled)["goal"])

    def test_transport_exact_dependencies_and_wrong_bridge(self):
        a,b = schema("Int"),schema("Nat","le")
        source = record(a,{"kind":"strategy","strategy":"intro_reflexivity"})
        bridge = record(s.bridge(a,b),bridge_recipe())
        recipe = {"kind":"kernel_compose","rule":"semantic_transport",
                  "source":source["id"],"bridge":bridge["id"]}
        proof = c.translate(b,recipe,[source,bridge])
        self.assertIn("stored_proof_1 semantic_arg_0).mp",proof)
        self.assertIn("«cast»",proof)
        with self.assertRaises(ValueError):
            c.translate(schema("Nat","false"),recipe,[source,bridge])
        with self.assertRaises(ValueError):
            c.translate(b,recipe,[source])
        wrong = record(s.bridge(schema("Nat"),b),bridge_recipe())
        with self.assertRaises(ValueError):
            c.translate(b,{**recipe,"bridge":wrong["id"]},[source,wrong])

    def test_catalog_restart_and_automatic_feedback(self):
        with tempfile.TemporaryDirectory() as directory:
            m = tm.TheoremMemory(":memory:",mathlib_root="unused")
            self.addCleanup(m.close)
            path = Path(directory)/"semantic.sqlite"
            with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
                source = seed(m,schema())
                lab = s.SemanticLab(path,m)
                lab.add(source)
                src = t.fingerprint(schema())
                dst = lab.propose(schema("Nat","le"))
                self.assertEqual(lab.definition(src)["name"],"predicate_"+src)
                lab._expand()
                lab.close()
                lab = s.SemanticLab(path,m)
                try:
                    self.assertEqual(lab._work()["status"],"proved")
                    bridge = lab.equivalence(src,dst)
                    self.assertIsNotNone(bridge)
                    event = lab._transfer()
                    self.assertEqual(event["status"],"transferred")
                    rid = event["proof"]
                    self.assertEqual(m.replay(rid)["record"]["dependencies"],[source,bridge])
                    self.assertIsNotNone(lab.db.execute(
                        "SELECT 1 FROM kernel_theory_member WHERE project=? AND signature=?",
                        (lab.project,dst)).fetchone())
                    m.quarantine(bridge,"withdrawn")
                    with self.assertRaises((ValueError,tm.ReplayFailure)):
                        lab.equivalence(src,dst)
                finally:
                    lab.close()

    def test_unavailable_definition_not_catalogued(self):
        m = tm.TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(m.close)
        lab = s.SemanticLab(":memory:",m)
        self.addCleanup(lab.close)
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            with self.assertRaises(tm.ReplayFailure):
                lab.propose(schema())
        self.assertEqual(lab.db.execute("SELECT count(*) FROM semantic_definition").fetchone()[0],0)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_definition_cast_transfer_and_refusal(self):
        root = os.environ["MATHOS_MATHLIB_ROOT"]
        m = tm.TheoremMemory(":memory:",mathlib_root=root)
        other = tm.TheoremMemory(":memory:",mathlib_root=root)
        self.addCleanup(m.close)
        self.addCleanup(other.close)
        lab = s.SemanticLab(":memory:",m)
        self.addCleanup(lab.close)
        a,b = schema("Int"),schema("Nat","le")
        source = seed(m,a)
        lab.add(source)
        dst = lab.propose(b)
        self.assertEqual(m.replay(lab.definition(dst)["witness"])["evidence"]["status"],"kernel_checked")
        eq = c.admit(m,s.bridge(a,b),bridge_recipe())
        rid = c.admit(m,b,{"kind":"kernel_compose","rule":"semantic_transport",
                          "source":source,"bridge":eq})
        self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        packet = list(portable.export_records(m,rid))
        self.assertEqual(portable.import_records(other,packet,rid,b,tm.MATHLIB_PROFILE)["id"],rid)
        with self.assertRaises(tm.ReplayFailure):
            c.admit(m,s.bridge(a,schema("Nat","false")),bridge_recipe())


if __name__ == "__main__":
    unittest.main()
