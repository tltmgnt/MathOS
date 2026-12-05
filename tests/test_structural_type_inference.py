import os
import unittest
from unittest.mock import patch

from remetheon.memory.structural_type_inference import Types, Conflict, infer, specialize_typed
from remetheon.memory.theorem_memory import TheoremMemory, INIT_PROFILE
from remetheon.memory.theorem_schema import reflexive_schema_term
from remetheon.memory.universal_ir import obligation


def graph(*nodes):
    return {"nodes":list(nodes),"root":len(nodes)-1}


def const(name):
    return {"op":"const","name":name}


def app(fn,*args):
    return {"op":"app","fn":fn,"args":list(args)}


def nat(n):
    return {"op":"nat","value":n}


NAT=graph(const("Nat"))
NIL=graph(const("List.nil"))
LIST_NAT=graph(const("List"),const("Nat"),app(0,1))
SCHEMA=graph(const("Nat"),{"op":"var","binder":0},{"op":"eq","left":1,"right":1},
             {"op":"forall","binder":0,"domain":0,"body":2})
TARGET=graph(nat(7),{"op":"eq","left":0,"right":0})
BAD_TARGET=graph(const("Bool.true"),{"op":"eq","left":0,"right":0})


def root_type(result):
    return result["type"]["nodes"][result["type"]["root"]]


class StructuralTypeInferenceTests(unittest.TestCase):
    def test_polymorphic_instantiation_and_annotation(self):
        result=infer(graph(const("id"),nat(4),app(0,1)),work_cap=1000)
        self.assertEqual(result["status"],"inferred",result)
        self.assertEqual(root_type(result),{"op":"atom","name":"Nat"})
        self.assertEqual(infer(NIL,work_cap=1000)["status"],"ambiguous")
        result=infer(NIL,expected=LIST_NAT,work_cap=1000)
        self.assertEqual(result["status"],"inferred",result)
        self.assertEqual(root_type(result)["name"],"List")
        self.assertEqual(result["type"]["nodes"][root_type(result)["args"][0]]["name"],"Nat")
        # Reuse one syntactic id node at two distinct polymorphic types.
        pair=graph(const("id"),nat(1),app(0,1),const("Bool.true"),app(0,3),
                   const("Prod.mk"),app(5,2,4))
        result=infer(pair,work_cap=1000)
        self.assertEqual(result["status"],"inferred",result)
        root=root_type(result)
        self.assertEqual(root["name"],"Prod")
        self.assertEqual([result["type"]["nodes"][i]["name"] for i in root["args"]],["Nat","Bool"])
        cons=graph(const("List.cons"),nat(3),const("List.nil"),app(0,1,2))
        self.assertEqual(infer(cons,work_cap=1000)["status"],"inferred")

    def test_scoped_binders_and_conflicts(self):
        lam=graph(const("Nat"),{"op":"var","binder":0},
                  {"op":"lambda","binder":0,"domain":0,"body":1})
        r=infer(lam,work_cap=1000)
        self.assertEqual(root_type(r)["op"],"arrow")
        self.assertEqual(infer(SCHEMA,work_cap=1000)["status"],"inferred")
        self.assertEqual(root_type(infer(SCHEMA,work_cap=1000))["name"],"Prop")
        bad=graph(const("Nat.add"),nat(1),const("Bool.true"),app(0,1,2))
        self.assertEqual(infer(bad,work_cap=1000)["status"],"fragment_conflict")
        self.assertEqual(infer(graph(const("Eq.refl")),work_cap=1000)["status"],"unsupported")
        self.assertEqual(infer(TARGET,work_cap=0)["status"],"deferred")
        self.assertEqual(infer(graph({"op":"var","binder":0}),work_cap=1000)["status"],"invalid")
        self.assertEqual(infer(NIL,expected=NAT,work_cap=1000)["status"],"fragment_conflict")
        shadow=graph(const("Nat"),const("Bool"),{"op":"var","binder":0},
                     {"op":"lambda","binder":0,"domain":1,"body":2},
                     {"op":"lambda","binder":0,"domain":0,"body":3})
        result=infer(shadow,work_cap=1000)
        self.assertEqual(result["status"],"inferred")
        nodes=result["type"]["nodes"]
        inner=nodes[root_type(result)["args"][1]]
        self.assertEqual([nodes[j]["name"] for j in inner["args"]],["Bool","Bool"])

    def test_occurs_check(self):
        t=Types()
        m=t.meta()
        with self.assertRaises(Conflict):
            t.unify(m,t.arrow(t.atom("Nat"),m))

    def _specialize(self):
        m=TheoremMemory(":memory:")
        try:
            source=m.admit(SCHEMA,{"kind":"term","term":reflexive_schema_term(SCHEMA)})
            bad=specialize_typed(m,BAD_TARGET,source,work_cap=10000,check_cap=0)
            self.assertEqual(bad["status"],"unresolved",bad)
            self.assertEqual(bad["usage"]["checker_calls"],0)
            denied=specialize_typed(m,TARGET,source,work_cap=10000,check_cap=0)
            self.assertEqual(denied["status"],"deferred",denied)
            result=specialize_typed(m,TARGET,source,work_cap=10000,check_cap=10)
            self.assertEqual(result["status"],"proved",result)
            self.assertEqual(m.replay(result["proof"])["evidence"]["id"],obligation(TARGET)["id"])
            m.quarantine(source,"withdrawn")
            self.assertNotEqual(specialize_typed(m,TARGET,source,work_cap=10000,check_cap=10)["status"],"proved")
        finally:
            m.close()

    def test_simulated_specialization(self):
        with patch("remetheon.memory.general_theorem.check",
                   side_effect=lambda g,**kw:{**obligation(g),"status":"kernel_checked"}):
            self._specialize()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_actual_specialization(self):
        self._specialize()


if __name__=="__main__":
    unittest.main()
