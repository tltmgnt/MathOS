import json
import os
import unittest

from mathos.research import nat_conjectures as nat
from mathos.research.symbolic_polynomials import certify,verify,theorem
from mathos.research.symbolic_sequences import (
    summation_certificate,verify_summation,summation_graph,prove_summation,
)
from remetheon.memory.theorem_memory import TheoremMemory,MATHLIB_PROFILE,ReplayFailure
from remetheon.memory.universal_ir import render
from remetheon.memory.mathlib_adapter import MATHLIB_CONSTANTS


def universe(n,*nodes):
    return nat.universe(n,list(nodes))


def var(i): return {"op":"var","index":i}
def num(n): return {"op":"nat","value":n}
def add(a,b): return {"op":"add","left":a,"right":b}
def mul(a,b): return {"op":"mul","left":a,"right":b}


DISTRIBUTIVE=universe(3,var(0),var(1),var(2),add(1,2),mul(0,3),
                      mul(0,1),mul(0,2),add(5,6))
# sum (2*i+1) = n*n
ODD=universe(1,var(0),num(2),num(1),mul(1,0),add(3,2),mul(0,0))
# 2 * sum (i+1) = n*(n+1)
TRIANGULAR=universe(1,var(0),num(1),add(0,1),mul(0,2))


class SymbolicInfiniteTests(unittest.TestCase):
    def test_universal_identity_and_refutation(self):
        u=DISTRIBUTIVE
        c=certify(u,4,7)
        self.assertEqual(c["status"],"identity")
        self.assertTrue(verify(u,4,7,json.loads(json.dumps(c))))
        bad=certify(u,4,5)
        self.assertEqual(bad["status"],"counterexample")
        self.assertTrue(verify(u,4,5,bad))
        w=bad["witness"]
        xs=[int(x,16) for x in w["assignment"]]
        v=nat.values(u,xs)
        self.assertNotEqual(v[4],v[5])
        w["assignment"]=["0"]*3
        self.assertFalse(verify(u,4,5,bad))
        c["trace"][4]=[]
        self.assertFalse(verify(u,4,7,c))

    def test_symbolic_depth_and_large_exponents(self):
        nodes=[var(0)]
        for i in range(1,301):
            nodes.append(mul(i-1,i-1))
        u=nat.universe(1,nodes)
        c=certify(u,300,300)
        self.assertEqual(c["trace"][-1],[[[2**300],"1"]])
        self.assertTrue(verify(u,300,300,c))
        # 90 variables, no enumeration of the Cartesian domain.
        u=universe(90,var(89),var(0),mul(0,1),mul(1,0))
        self.assertTrue(verify(u,2,3,certify(u,2,3)))
        self.assertEqual(certify(u,2,3)["status"],"identity")
        u=universe(0,num(4),num(5))
        self.assertTrue(verify(u,0,1,certify(u,0,1)))

    def test_telescoping_and_exact_graph(self):
        for u,p,q,k in ((ODD,4,5,1),(TRIANGULAR,2,3,2)):
            c=summation_certificate(u,p,q,k)
            self.assertEqual(c["status"],"telescoping")
            self.assertTrue(verify_summation(u,p,q,k,json.loads(json.dumps(c))))
            for n in range(15):
                self.assertEqual(k*sum(nat.values(u,[i])[p] for i in range(n)),nat.values(u,[n])[q])
            g=summation_graph(u,p,q,k)
            s=render(g,allowed_constants=MATHLIB_CONSTANTS)
            self.assertIn("«Finset».«sum»",s)
            self.assertIn("∀",s)
            self.assertIn("fun",s)
            self.assertFalse(verify_summation(u,p,q,k+1,c))
            c["base"]="1"
            self.assertFalse(verify_summation(u,p,q,k,c))
        fail=summation_certificate(ODD,4,5,2)
        self.assertEqual(fail["status"],"conditions_failed")
        self.assertTrue(verify_summation(ODD,4,5,2,fail))

    def test_wrong_initial_value(self):
        # q(n)=n+1 satisfies the increment equation for p=1,
        # but is not the partial sum starting at zero.
        u=universe(1,var(0),num(1),add(0,1))
        c=summation_certificate(u,1,2)
        self.assertEqual(c["recurrence"]["status"],"identity")
        self.assertEqual(c["status"],"conditions_failed")
        self.assertTrue(verify_summation(u,1,2,1,c))

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_universal_kernel_replay(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"],timeout=60)
        try:
            c=certify(DISTRIBUTIVE,4,7)
            r=theorem(m,DISTRIBUTIVE,4,7,c)
            self.assertEqual(r["status"],"universal_identity_checked")
            self.assertEqual(m.replay(r["proof"])["evidence"]["status"],"kernel_checked")
            r=theorem(m,DISTRIBUTIVE,4,5,certify(DISTRIBUTIVE,4,5))
            self.assertEqual(r["status"],"counterinstance_checked")
            for u,p,q,k in ((ODD,4,5,1),(TRIANGULAR,2,3,2)):
                try:
                    r=prove_summation(m,u,p,q,k,summation_certificate(u,p,q,k))
                except ReplayFailure as exc:
                    self.fail(str(exc.report))
                self.assertEqual(m.replay(r["proof"])["evidence"]["status"],"kernel_checked")
            with self.assertRaises(ValueError):
                prove_summation(m,ODD,4,5,2,summation_certificate(ODD,4,5,2))
        finally:
            m.close()



class AlgebraicDiscoveryTests(unittest.TestCase):
    def test_discover_identity_and_transport(self):
        from mathos.research.algebraic_discovery import identity_candidates, analogy_graph, CARRIERS
        from remetheon.memory.mathlib_adapter import contract
        self.assertIn((4, 7), list(identity_candidates(DISTRIBUTIVE)))
        self.assertNotIn((4, 5), list(identity_candidates(DISTRIBUTIVE)))
        goals = []
        for carrier in CARRIERS:
            graph = analogy_graph(DISTRIBUTIVE, 4, 7, carrier)
            goal = contract(graph)
            self.assertIn("«" + carrier + "»", goal["goal"])
            goals.append(goal["id"])
        self.assertEqual(len(set(goals)), len(CARRIERS))
        with self.assertRaises(ValueError):
            analogy_graph(DISTRIBUTIVE, 4, 7, "Matrix")

    def test_construct_closed_form_without_candidate(self):
        from mathos.research.algebraic_discovery import synthesize_summation
        # Supply only the summand, not q(n).
        odd = universe(1,var(0),num(2),num(1),mul(1,0),add(3,2))
        triangular = universe(1,var(0),num(1),add(0,1))
        for u,p,scale,coefficients in ((odd,4,1,[[2,"1"]]),
                                      (triangular,2,2,[[1,"1"],[2,"1"]])):
            proposal = synthesize_summation(u,p)
            self.assertEqual(proposal["status"],"conjecture")
            self.assertEqual(proposal["scale"],scale)
            self.assertEqual(proposal["coefficients"],coefficients)
            extended,q = proposal["universe"],proposal["closed_form"]
            self.assertTrue(verify_summation(extended,p,q,scale,proposal["certificate"]))
            for n in range(15):
                self.assertEqual(nat.values(extended,[n])[q],
                                 scale*sum(nat.values(u,[i])[p] for i in range(n)))
        # Sum i requires a negative coefficient in the monomial basis.
        signed = synthesize_summation(universe(1,var(0)),0)
        self.assertEqual(signed["status"],"unsupported_signed_coefficients")
        self.assertEqual(signed["scale"],2)
        self.assertEqual(signed["coefficients"],[[1,"-1"],[2,"1"]])
        from remetheon.proof_analysis.research_cost import limit_discovery_cost
        from remetheon.proof_analysis.tga_engine import ResourceLimitError
        with limit_discovery_cost(work_cap=1,check_cap=0):
            with self.assertRaises(ResourceLimitError):
                synthesize_summation(odd,4)

    def _verification(self, memory):
        from mathos.research.algebraic_discovery import (
            CARRIERS, verify_analogy, synthesize_summation, verify_generated_sum,
        )
        self.assertEqual(verify_analogy(memory,DISTRIBUTIVE,4,5,"Nat",
                         work_cap=10000,check_cap=10)["status"],"not_polynomial_identity")
        self.assertEqual(verify_analogy(memory,DISTRIBUTIVE,4,7,"Nat",
                         work_cap=1,check_cap=10)["status"],"deferred")
        self.assertEqual(memory.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
        proofs = []
        for carrier in CARRIERS:
            r = verify_analogy(memory,DISTRIBUTIVE,4,7,carrier,
                               work_cap=10000,check_cap=2)
            self.assertEqual(r["status"],"kernel_checked",r)
            self.assertEqual(r["usage"]["checker_calls"],2)
            self.assertEqual(memory.replay(r["proof"])["record"]["dependencies"],[])
            proofs.append(r["proof"])
        self.assertEqual(len(set(proofs)),len(CARRIERS))
        u = universe(1,var(0),num(2),num(1),mul(1,0),add(3,2))
        candidate = synthesize_summation(u,4)
        result = verify_generated_sum(memory,candidate,work_cap=10000,check_cap=2)
        self.assertEqual(result["status"],"kernel_checked",result)
        self.assertEqual(memory.replay(result["proof"])["record"]["recipe"]["strategy"],
                         "nat_sum_induction")
        candidate["certificate"]["base"]="1"
        before=memory.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0]
        with self.assertRaises(ValueError):
            verify_generated_sum(memory,candidate,work_cap=10000,check_cap=2)
        self.assertEqual(memory.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],before)

    def test_simulated_independent_carrier_replay(self):
        from unittest.mock import patch
        from remetheon.memory.mathlib_adapter import contract
        def simulated(graph,**kwargs):
            return {**contract(graph),"status":"kernel_checked"}
        m=TheoremMemory(":memory:",mathlib_root="/simulated")
        try:
            with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
                self._verification(m)
        finally:
            m.close()

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_independent_carrier_replay(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"],timeout=60)
        try:
            self._verification(m)
        finally:
            m.close()



class SignedRecurrenceTests(unittest.TestCase):
    def _lifecycle(self, mathlib_root, simulated=False):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from mathos.research.signed_recurrence import (
            SignedRecurrenceResearch, verify_candidate, signed_sum_graph,
        )
        from remetheon.memory.mathlib_adapter import contract
        u = universe(1,var(0))
        with TemporaryDirectory() as directory:
            path = Path(directory) / "signed.sqlite"
            mem = TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                project = SignedRecurrenceResearch(mem,u,0)
                first = project.advance(work_cap=1,check_cap=0)
                self.assertEqual(first["remaining_power"],2)
                self.assertEqual(first["result"]["status"],"deferred")
                second = project.advance(work_cap=3,check_cap=0)
                self.assertEqual(second["remaining_power"],1)
                self.assertEqual(second["result"]["status"],"deferred")
                saved = project.snapshot()
            finally:
                mem.close()
            mem = TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                project = SignedRecurrenceResearch(mem,u,0)
                self.assertEqual(project.snapshot(),saved)
                generated = project.advance(work_cap=10000,check_cap=0)
                self.assertEqual(generated["result"]["status"],"conjecture")
                candidate = generated["candidate"]
                self.assertEqual(candidate["scale"],2)
                self.assertEqual(candidate["coefficients"],[[1,"-1"],[2,"1"]])
                self.assertTrue(verify_candidate(u,0,candidate))
                self.assertEqual(mem.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
                damaged = json.loads(json.dumps(candidate))
                damaged["coefficients"][0][1]="1"
                self.assertFalse(verify_candidate(u,0,damaged))
                with self.assertRaises(ValueError):
                    signed_sum_graph(u,0,damaged)
                admitted = project.advance(work_cap=10000,check_cap=1)
                self.assertEqual(admitted["result"]["status"],"deferred",admitted)
                self.assertIsNotNone(admitted["pending_proof"])
                saved = project.snapshot()
            finally:
                mem.close()
            mem = TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                project = SignedRecurrenceResearch(mem,u,0)
                self.assertEqual(project.snapshot(),saved)
                result = project.advance(work_cap=10000,check_cap=1)
                self.assertEqual(result["result"]["status"],"kernel_checked",result)
                rid = result["result"]["proof"]
                item = mem.replay(rid)
                exact = signed_sum_graph(u,0,candidate)
                self.assertEqual(item["record"]["graph"],exact)
                self.assertEqual(item["evidence"]["id"],contract(exact)["id"])
                self.assertEqual(item["record"]["recipe"]["strategy"],"signed_sum_induction")
                self.assertEqual(mem.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],1)
                mem.quarantine(rid,"withdraw signed identity")
                self.assertNotEqual(project.advance(work_cap=10000,check_cap=1)
                                    ["result"]["status"],"kernel_checked")
            finally:
                mem.close()

    def test_simulated_signed_restart(self):
        from unittest.mock import patch
        from remetheon.memory.mathlib_adapter import contract
        def simulated(graph,**kwargs):
            return {**contract(graph),"status":"kernel_checked"}
        with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
            self._lifecycle("/simulated")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_signed_restart(self):
        self._lifecycle(os.environ["MATHOS_MATHLIB_ROOT"])

    def test_signed_polynomial_examples_and_zero(self):
        from mathos.research.signed_recurrence import SignedRecurrenceResearch, verify_candidate
        m=TheoremMemory(":memory:")
        try:
            # 6 * sum i^2 = 2*n^3 - 3*n^2 + n
            u=universe(1,var(0),mul(0,0))
            result=SignedRecurrenceResearch(m,u,1).advance(work_cap=10000,check_cap=0)
            self.assertEqual(result["result"]["status"],"conjecture")
            c=result["candidate"]
            self.assertEqual(c["scale"],6)
            self.assertEqual(c["coefficients"],[[1,"1"],[2,"-3"],[3,"2"]])
            self.assertTrue(verify_candidate(u,1,c))
            zero=universe(1,num(0))
            r=SignedRecurrenceResearch(m,zero,0).advance(work_cap=10000,check_cap=0)
            self.assertEqual(r["candidate"]["coefficients"],[])
            self.assertEqual(r["candidate"]["scale"],1)
            self.assertTrue(verify_candidate(zero,0,r["candidate"]))
        finally:
            m.close()



class HigherDifferenceResearchTests(unittest.TestCase):
    def _multivariate(self):
        # p(x,y) = x^2*y
        return universe(2,var(0),var(1),mul(0,0),mul(2,1))

    def test_infer_directional_orders(self):
        from mathos.research.higher_difference import HigherDifferenceResearch, verify_recurrence
        u=self._multivariate()
        m=TheoremMemory(":memory:")
        try:
            for direction,order in (([1,0],3),([0,1],2),([1,1],4),([2,0],3)):
                r=HigherDifferenceResearch(m,u,3,direction).advance(work_cap=100000,check_cap=0)
                self.assertEqual(r["result"]["status"],"conjecture",r)
                c=r["candidate"]
                self.assertEqual(c["order"],order)
                self.assertTrue(verify_recurrence(u,3,direction,c))
                for wrong in (order-1,order+1):
                    self.assertFalse(verify_recurrence(u,3,direction,{**c,"order":wrong}))
                self.assertFalse(verify_recurrence(u,3,[3,1],c))
                self.assertEqual(m.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
            # Positive order one for the zero or shift-invariant polynomial.
            for z,root,direction in ((universe(1,num(0)),0,[1]),(u,1,[1,0])):
                r=HigherDifferenceResearch(m,z,root,direction).advance(work_cap=1000,check_cap=0)
                self.assertEqual(r["candidate"]["order"],1)
            with self.assertRaises(ValueError):
                HigherDifferenceResearch(m,u,3,[0,0])
            with self.assertRaises(ValueError):
                HigherDifferenceResearch(m,u,3,[1,-1])
            # No fixed order cap in the supplied polynomial grammar.
            high=universe(1,var(0),mul(0,0),mul(1,1),mul(2,2))
            r=HigherDifferenceResearch(m,high,3,[1]).advance(work_cap=100000,check_cap=0)
            self.assertEqual(r["candidate"]["order"],9)
        finally:
            m.close()

    def _lifecycle(self, mathlib_root):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from mathos.research.higher_difference import (
            HigherDifferenceResearch, recurrence_graph, verify_recurrence,
        )
        from remetheon.memory.mathlib_adapter import contract
        u=self._multivariate()
        direction=[1,0]
        with TemporaryDirectory() as directory:
            path=Path(directory)/"difference.sqlite"
            m=TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                project=HigherDifferenceResearch(m,u,3,direction)
                first=project.advance(work_cap=4,check_cap=0)
                self.assertEqual(first["difference_order"],0)
                self.assertEqual(first["result"]["status"],"deferred")
                second=project.advance(work_cap=7,check_cap=0)
                self.assertEqual(second["difference_order"],1)
                self.assertEqual(second["result"]["status"],"deferred")
                saved=project.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                project=HigherDifferenceResearch(m,u,3,direction)
                self.assertEqual(project.snapshot(),saved)
                proposal=project.advance(work_cap=100000,check_cap=0)
                self.assertEqual(proposal["result"]["status"],"conjecture",proposal)
                candidate=proposal["candidate"]
                self.assertEqual(candidate["order"],3)
                self.assertTrue(verify_recurrence(u,3,direction,candidate))
                self.assertEqual(m.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
                with self.assertRaises(ValueError):
                    recurrence_graph(u,3,direction,{**candidate,"order":2})
                admitted=project.advance(work_cap=100000,check_cap=1)
                self.assertEqual(admitted["result"]["status"],"deferred",admitted)
                self.assertIsNotNone(admitted["pending_proof"])
                saved=project.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                project=HigherDifferenceResearch(m,u,3,direction)
                self.assertEqual(project.snapshot(),saved)
                checked=project.advance(work_cap=100000,check_cap=1)
                self.assertEqual(checked["result"]["status"],"kernel_checked",checked)
                rid=checked["result"]["proof"]
                item=m.replay(rid)
                exact=recurrence_graph(u,3,direction,candidate)
                self.assertEqual(item["record"]["graph"],exact)
                self.assertEqual(item["evidence"]["id"],contract(exact)["id"])
                self.assertEqual(item["record"]["dependencies"],[])
                self.assertEqual(m.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],1)
                m.quarantine(rid,"withdraw directional identity")
                self.assertNotEqual(project.advance(work_cap=100000,check_cap=1)
                                    ["result"]["status"],"kernel_checked")
            finally:
                m.close()

    def test_simulated_higher_difference_restart(self):
        from unittest.mock import patch
        from remetheon.memory.mathlib_adapter import contract
        def simulated(graph,**kwargs):
            return {**contract(graph),"status":"kernel_checked"}
        with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
            self._lifecycle("/simulated")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_higher_difference_restart(self):
        self._lifecycle(os.environ["MATHOS_MATHLIB_ROOT"])



class MixedInvariantResearchTests(unittest.TestCase):
    def _polynomial(self):
        # x^2 + y^2 has a genuinely mixed minimal annihilator.
        return universe(2,var(0),var(1),mul(0,0),mul(1,1),add(2,3))

    def test_minimal_boundary_and_nonminimal_rejection(self):
        from mathos.research.mixed_invariants import MixedInvariantResearch, verify_mixed
        m=TheoremMemory(":memory:")
        try:
            for u,root,expected in (
                (self._polynomial(),4,{(3,0),(1,1),(0,3)}),
                (universe(2,var(0),var(1),mul(0,0),mul(2,1)),3,{(3,0),(0,2)}),
                (universe(2,num(0)),0,{(1,0),(0,1)}),
                (universe(2,num(7)),0,{(1,0),(0,1)}),
            ):
                p=MixedInvariantResearch(m,u,root)
                r=p.advance(work_cap=100000,check_cap=0,mode="discover")
                self.assertEqual(r["result"]["status"],"phase_exhausted",r)
                self.assertEqual(r["frontier"],0)
                candidates=[entry["candidate"] for entry in p.candidates()]
                self.assertEqual({tuple(c["order"]) for c in candidates},expected)
                for c in candidates:
                    self.assertTrue(verify_mixed(u,root,c))
                    self.assertFalse(verify_mixed(u,root,{**c,"order":[0,0]}))
                    self.assertFalse(verify_mixed(u,root,{**c,"order":[4,4]}))
                    self.assertFalse(verify_mixed(u,root,{**c,"problem":"wrong"}))
                self.assertEqual(m.db.execute(
                    "SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
            p=MixedInvariantResearch(m,self._polynomial(),4)
            c=next(p.candidates())["candidate"]
            self.assertFalse(verify_mixed(self._polynomial(),4,{**c,"order":[2,1]}))
        finally:
            m.close()

    def _lifecycle(self,mathlib_root):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from mathos.research.mixed_invariants import MixedInvariantResearch, mixed_graph
        from remetheon.memory.mathlib_adapter import contract
        u=self._polynomial()
        with TemporaryDirectory() as directory:
            path=Path(directory)/"mixed.sqlite"
            m=TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                p=MixedInvariantResearch(m,u,4)
                r=p.advance(work_cap=5,check_cap=0,mode="discover")
                self.assertEqual(r["steps"],0)
                self.assertEqual(r["result"]["status"],"deferred")
                r=p.advance(work_cap=9,check_cap=0,mode="discover")
                self.assertEqual(r["steps"],1,r)
                self.assertEqual(r["result"]["status"],"deferred")
                saved=p.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                p=MixedInvariantResearch(m,u,4)
                self.assertEqual(p.snapshot(),saved)
                r=p.advance(work_cap=100000,check_cap=0,mode="discover")
                self.assertEqual(r["pending"],3,r)
                self.assertEqual(r["frontier"],0)
                self.assertEqual(m.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
                r=p.advance(work_cap=100000,check_cap=1,mode="verify")
                self.assertEqual(r["result"]["status"],"deferred",r)
                self.assertEqual(r["verified_history"],0)
                self.assertEqual(sum(entry["proof"] is not None for entry in p.candidates()),1)
                saved=p.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                p=MixedInvariantResearch(m,u,4)
                self.assertEqual(p.snapshot(),saved)
                r=p.advance(work_cap=100000,check_cap=1,mode="verify")
                self.assertEqual(r["result"]["status"],"kernel_checked",r)
                for _ in range(2):
                    r=p.advance(work_cap=100000,check_cap=2,mode="verify")
                    self.assertEqual(r["result"]["status"],"kernel_checked",r)
                self.assertEqual(p.snapshot()["verified_history"],3)
                for entry in p.candidates():
                    self.assertEqual(entry["status"],"verified")
                    c=entry["candidate"]
                    exact=mixed_graph(u,4,c)
                    item=m.replay(entry["proof"])
                    self.assertEqual(item["record"]["graph"],exact)
                    self.assertEqual(item["evidence"]["id"],contract(exact)["id"])
                    self.assertEqual(item["record"]["dependencies"],[])
                    self.assertEqual(p.replay(c,work_cap=100000,check_cap=1)["status"],
                                     "kernel_checked")
                entry=next(p.candidates())
                m.quarantine(entry["proof"],"withdraw mixed invariant")
                self.assertNotEqual(p.replay(entry["candidate"],work_cap=100000,check_cap=1)
                                    ["status"],"kernel_checked")
            finally:
                m.close()

    def test_simulated_mixed_invariant_restart(self):
        from unittest.mock import patch
        from remetheon.memory.mathlib_adapter import contract
        def simulated(graph,**kwargs):
            return {**contract(graph),"status":"kernel_checked"}
        with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
            self._lifecycle("/simulated")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_mixed_invariant_restart(self):
        self._lifecycle(os.environ["MATHOS_MATHLIB_ROOT"])



class OperatorAlgebraResearchTests(unittest.TestCase):
    def _problem(self):
        from mathos.research.operator_algebra import signed_polynomial
        return signed_polynomial(2,[([1,0],1),([0,1],-1)])

    def test_signed_relations_and_nonmonomial_dependency(self):
        from mathos.research.operator_algebra import (
            OperatorAlgebraResearch, signed_polynomial, verify_relation,
        )
        m=TheoremMemory(":memory:")
        try:
            problem=self._problem()
            p=OperatorAlgebraResearch(m,problem)
            r=p.advance(work_cap=100000,check_cap=0,mode="discover")
            self.assertEqual(r["result"]["status"],"phase_exhausted",r)
            self.assertEqual(r["rank"],2)
            self.assertEqual(r["frontier"],0)
            self.assertEqual(len(r["relations"]),2)
            operators=[e["candidate"]["operator"] for e in r["relations"]]
            self.assertIn([[[0,1],"1"],[[1,0],"1"]],operators)
            self.assertIn([[[0,2],"1"]],operators)
            for entry in r["relations"]:
                c=entry["candidate"]
                self.assertTrue(verify_relation(problem,c))
                self.assertFalse(verify_relation(problem,{**c,"problem":"wrong"}))
                self.assertFalse(verify_relation(problem,{**c,"operator":[[[1,0],"1"]]}))
            c=r["relations"][0]["candidate"]
            self.assertFalse(verify_relation(problem,{**c,"operator":[[[0,1],"2"],[[1,0],"2"]]}))
            # The zero polynomial is annihilated even by the identity operator.
            zero=signed_polynomial(2,[([1,0],7),([1,0],-7)])
            z=OperatorAlgebraResearch(m,zero).advance(work_cap=10000,check_cap=0,mode="discover")
            self.assertEqual(z["rank"],0)
            self.assertEqual(z["relations"][0]["candidate"]["operator"],[[[0,0],"1"]])
            self.assertTrue(verify_relation(zero,z["relations"][0]["candidate"]))
            # Signed coefficient cancellation is not a support-only test.
            quadratic=signed_polynomial(2,[([2,0],1),([0,2],-1)])
            q=OperatorAlgebraResearch(m,quadratic).advance(work_cap=100000,check_cap=0,mode="discover")
            self.assertEqual(q["result"]["status"],"phase_exhausted",q)
            self.assertEqual(q["rank"],4)
            self.assertTrue(all(verify_relation(quadratic,e["candidate"]) for e in q["relations"]))
            self.assertEqual(m.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
        finally:
            m.close()

    def _lifecycle(self,mathlib_root):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from mathos.research.operator_algebra import OperatorAlgebraResearch, relation_graph
        from remetheon.memory.mathlib_adapter import contract
        problem=self._problem()
        with TemporaryDirectory() as directory:
            path=Path(directory)/"operators.sqlite"
            m=TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                p=OperatorAlgebraResearch(m,problem)
                r=p.advance(work_cap=1,check_cap=0,mode="discover")
                self.assertEqual(r["steps"],0)
                self.assertEqual(r["result"]["status"],"deferred")
                r=p.advance(work_cap=5,check_cap=0,mode="discover")
                self.assertEqual(r["steps"],1,r)
                self.assertEqual(r["rank"],1)
                self.assertEqual(r["result"]["status"],"deferred")
                saved=p.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                p=OperatorAlgebraResearch(m,problem)
                self.assertEqual(p.snapshot(),saved)
                r=p.advance(work_cap=100000,check_cap=0,mode="discover")
                self.assertEqual(len(r["relations"]),2)
                self.assertEqual(r["verified_history"],0)
                self.assertEqual(m.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
                r=p.advance(work_cap=100000,check_cap=1,mode="verify")
                self.assertEqual(r["result"]["status"],"deferred",r)
                self.assertEqual(r["verified_history"],0)
                self.assertIsNotNone(r["relations"][0]["proof"])
                saved=p.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                p=OperatorAlgebraResearch(m,problem)
                self.assertEqual(p.snapshot(),saved)
                r=p.advance(work_cap=100000,check_cap=1,mode="verify")
                self.assertEqual(r["result"]["status"],"kernel_checked",r)
                r=p.advance(work_cap=100000,check_cap=2,mode="verify")
                self.assertEqual(r["result"]["status"],"kernel_checked",r)
                self.assertEqual(r["verified_history"],2)
                for entry in r["relations"]:
                    goal=relation_graph(problem,entry["candidate"])
                    item=m.replay(entry["proof"])
                    self.assertEqual(item["record"]["graph"],goal)
                    self.assertEqual(item["evidence"]["id"],contract(goal)["id"])
                    self.assertEqual(item["record"]["dependencies"],[])
                    self.assertEqual(p.replay(entry["candidate"],work_cap=100000,check_cap=1)
                                     ["status"],"kernel_checked")
                entry=r["relations"][0]
                m.quarantine(entry["proof"],"withdraw operator relation")
                self.assertNotEqual(p.replay(entry["candidate"],work_cap=100000,check_cap=1)
                                    ["status"],"kernel_checked")
            finally:
                m.close()

    def test_simulated_operator_restart(self):
        from unittest.mock import patch
        from remetheon.memory.mathlib_adapter import contract
        def simulated(graph,**kwargs):
            return {**contract(graph),"status":"kernel_checked"}
        with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
            self._lifecycle("/simulated")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_operator_restart(self):
        self._lifecycle(os.environ["MATHOS_MATHLIB_ROOT"])



class OperatorIdealTests(unittest.TestCase):
    def _certificate(self,memory):
        from mathos.research.operator_algebra import OperatorAlgebraResearch,signed_polynomial
        from mathos.research.operator_ideal import certificate_from_research
        problem=signed_polynomial(2,[([1,0],1),([0,1],-1)])
        research=OperatorAlgebraResearch(memory,problem)
        r=research.advance(work_cap=100000,check_cap=0,mode="discover")
        self.assertEqual(r["frontier"],0,r)
        return problem,certificate_from_research(research)

    def test_complete_ideal_and_rational_reduction(self):
        from mathos.research.operator_ideal import verify_ideal,reduce_operator,verify_reduction
        m=TheoremMemory(":memory:")
        try:
            problem,c=self._certificate(m)
            self.assertTrue(verify_ideal(problem,c))
            self.assertEqual(c["standard"],[[0,0],[0,1]])
            self.assertEqual(len(c["generators"]),2)
            self.assertFalse(verify_ideal(problem,{**c,"generators":c["generators"][:1]}))
            self.assertFalse(verify_ideal(problem,{**c,"standard":[[0,0]]}))
            self.assertFalse(verify_ideal(problem,{**c,"standard":[[0,0],[0,1],[1,0]]}))
            self.assertFalse(verify_ideal(problem,{**c,"problem":"wrong"}))
            # (1/2) Delta_x^2 is in the ideal; Delta_x reduces to -Delta_y.
            member=reduce_operator(problem,c,[[[2,0],"1","2"]])
            self.assertTrue(member["member"])
            self.assertEqual(member["remainder"],[])
            self.assertTrue(verify_reduction(problem,c,member))
            nonmember=reduce_operator(problem,c,[[[1,0],"1","1"]])
            self.assertFalse(nonmember["member"])
            self.assertEqual(nonmember["remainder"],[[[0,1],"-1","1"]])
            self.assertTrue(verify_reduction(problem,c,nonmember))
            self.assertFalse(verify_reduction(problem,c,{**member,"quotients":[[],[]]}))
            self.assertFalse(verify_reduction(problem,c,{**nonmember,"member":True}))
            self.assertEqual(m.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
        finally:
            m.close()

    def test_zero_and_quadratic_ideals(self):
        from mathos.research.operator_algebra import OperatorAlgebraResearch,signed_polynomial
        from mathos.research.operator_ideal import certificate_from_research,verify_ideal,reduce_operator
        m=TheoremMemory(":memory:")
        try:
            for problem,rank in (
                (signed_polynomial(2,[]),0),
                (signed_polynomial(2,[([2,0],1),([0,2],-1)]),4),
                (signed_polynomial(1,[([3],1)]),4),
            ):
                p=OperatorAlgebraResearch(m,problem)
                with self.assertRaises(ValueError):
                    certificate_from_research(p)
                p.advance(work_cap=100000,check_cap=0,mode="discover")
                c=certificate_from_research(p)
                self.assertTrue(verify_ideal(problem,c))
                self.assertEqual(len(c["standard"]),rank)
                if rank==0:
                    self.assertTrue(reduce_operator(problem,c,[[[0,0],"1","1"]])["member"])
        finally:
            m.close()

    def _kernel(self,mathlib_root):
        from mathos.research.operator_ideal import reduce_operator,prove_member
        from mathos.research.operator_algebra import relation_graph
        from remetheon.memory.mathlib_adapter import contract
        m=TheoremMemory(":memory:",mathlib_root=mathlib_root,timeout=60)
        try:
            problem,c=self._certificate(m)
            witness=reduce_operator(problem,c,[[[2,0],"1","2"]])
            r=prove_member(m,problem,c,witness,work_cap=100000,check_cap=0)
            self.assertEqual(r["status"],"deferred")
            self.assertEqual(m.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
            r=prove_member(m,problem,c,witness,work_cap=100000,check_cap=2)
            self.assertEqual(r["status"],"kernel_checked",r)
            goal=relation_graph(problem,r["normalized_operator"])
            item=m.replay(r["proof"])
            self.assertEqual(item["record"]["graph"],goal)
            self.assertEqual(item["evidence"]["id"],contract(goal)["id"])
            self.assertEqual(item["record"]["dependencies"],[])
            self.assertEqual(r["normalized_operator"]["operator"],[[[2,0],"1"]])
            nonmember=reduce_operator(problem,c,[[[1,0],"1","1"]])
            with self.assertRaises(ValueError):
                prove_member(m,problem,c,nonmember,work_cap=100000,check_cap=2)
        finally:
            m.close()

    def test_simulated_ideal_member_replay(self):
        from unittest.mock import patch
        from remetheon.memory.mathlib_adapter import contract
        def simulated(graph,**kwargs):
            return {**contract(graph),"status":"kernel_checked"}
        with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
            self._kernel("/simulated")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_ideal_member_replay(self):
        self._kernel(os.environ["MATHOS_MATHLIB_ROOT"])



class PersistentOperatorReductionTests(unittest.TestCase):
    def _problem(self,m):
        from mathos.research.operator_algebra import OperatorAlgebraResearch,signed_polynomial
        from mathos.research.operator_ideal import certificate_from_research
        p=signed_polynomial(2,[([1,0],1),([0,1],-1)])
        research=OperatorAlgebraResearch(m,p)
        research.advance(work_cap=100000,check_cap=0,mode="discover")
        return p,certificate_from_research(research)

    def _lifecycle(self,mathlib_root):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from mathos.research.persistent_operator_reduction import PersistentOperatorReduction
        from mathos.research.operator_ideal import reduce_operator,verify_reduction
        with TemporaryDirectory() as directory:
            path=Path(directory)/"division.sqlite"
            m=TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                p,c=self._problem(m)
                # Delta_x^2 + (1/2) Delta_x Delta_y
                op=[[[1,1],"1","2"],[[2,0],"1","1"]]
                research=PersistentOperatorReduction(m,p,c,op)
                denied=research.advance(work_cap=0,check_cap=0)
                self.assertEqual(denied["result"]["status"],"deferred")
                self.assertEqual(denied["steps"],0)
                first=research.advance(work_cap=100000,check_cap=0,max_steps=1)
                self.assertEqual(first["steps"],1)
                self.assertEqual(first["result"]["status"],"deferred")
                self.assertGreater(first["pending_terms"],0)
                saved=research.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                research=PersistentOperatorReduction(m,p,c,op)
                self.assertEqual(research.snapshot(),saved)
                done=research.advance(work_cap=100000,check_cap=0)
                self.assertEqual(done["result"]["status"],"symbolic_member",done)
                self.assertEqual(done["witness"],reduce_operator(p,c,op))
                self.assertTrue(verify_reduction(p,c,done["witness"]))
                self.assertEqual(m.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
                admitted=research.advance(work_cap=100000,check_cap=1)
                self.assertEqual(admitted["result"]["status"],"deferred",admitted)
                self.assertIsNotNone(admitted["pending_proof"])
                saved=research.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                research=PersistentOperatorReduction(m,p,c,op)
                self.assertEqual(research.snapshot(),saved)
                done=research.advance(work_cap=100000,check_cap=1)
                self.assertEqual(done["result"]["status"],"kernel_checked",done)
                rid=done["result"]["proof"]
                from mathos.research.operator_algebra import relation_graph
                self.assertEqual(m.replay(rid)["record"]["graph"],
                                 relation_graph(p,done["result"]["normalized_operator"]))
                m.quarantine(rid,"withdraw derived relation")
                self.assertNotEqual(research.advance(work_cap=100000,check_cap=1)
                                    ["result"]["status"],"kernel_checked")
                nonmember=PersistentOperatorReduction(m,p,c,[[[1,0],"1","1"]])
                result=nonmember.advance(work_cap=100000,check_cap=0)
                self.assertEqual(result["result"]["status"],"symbolic_nonmember")
                self.assertTrue(verify_reduction(p,c,result["witness"]))
                zero=PersistentOperatorReduction(m,p,c,[]).advance(work_cap=100000,check_cap=0)
                self.assertEqual(zero["result"]["status"],"zero_operator")
            finally:
                m.close()

    def test_simulated_persistent_reduction(self):
        from unittest.mock import patch
        from remetheon.memory.mathlib_adapter import contract
        def simulated(graph,**kwargs):
            return {**contract(graph),"status":"kernel_checked"}
        with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
            self._lifecycle("/simulated")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_persistent_reduction(self):
        self._lifecycle(os.environ["MATHOS_MATHLIB_ROOT"])



class OperatorRefinementTests(unittest.TestCase):
    def test_local_transition_conservation_and_descent(self):
        from fractions import Fraction as F
        from mathos.research.operator_refinement import verify_transition
        # Generator Dx+Dy; divide Dx^2 by it once.
        basis=[{(1,0):F(1),(0,1):F(1)}]
        before=({(2,0):F(1)},[{}],{})
        after=({(1,1):F(-1)},[{(1,0):F(1)}],{})
        self.assertTrue(verify_transition(basis,before,after))
        self.assertFalse(verify_transition(basis,before,before))
        self.assertFalse(verify_transition(basis,before,({},[{}],{(2,0):F(1)})))
        self.assertFalse(verify_transition(basis,before,({},[{(1,0):F(1)}],{})))
        self.assertFalse(verify_transition(basis,before,
                         ({(1,1):F(-1)},[{(0,1):F(1)}],{})))
        irreducible=({(0,1):F(1)},[{}],{})
        self.assertTrue(verify_transition(basis,irreducible,({},[{}],{(0,1):F(1)})))

    def _kernel(self,mathlib_root):
        from mathos.research.operator_algebra import OperatorAlgebraResearch,signed_polynomial
        from mathos.research.operator_ideal import certificate_from_research,reduce_operator
        from mathos.research.operator_refinement import quotient_graph,prove_quotient
        from mathos.research.persistent_operator_reduction import PersistentOperatorReduction
        from remetheon.memory.mathlib_adapter import contract
        m=TheoremMemory(":memory:",mathlib_root=mathlib_root,timeout=60)
        try:
            p=signed_polynomial(2,[([1,0],1),([0,1],-1)])
            research=OperatorAlgebraResearch(m,p)
            research.advance(work_cap=100000,check_cap=0,mode="discover")
            c=certificate_from_research(research)
            # Both member and nonmember quotient equations are valid.
            for op in ([[[2,0],"1","2"]],[[[1,0],"1","3"]]):
                division=PersistentOperatorReduction(m,p,c,op)
                report=division.advance(work_cap=100000,check_cap=0)
                w=report["witness"]
                self.assertEqual(w,reduce_operator(p,c,op))
                goal=quotient_graph(p,c,w)
                denied=prove_quotient(m,p,c,w,work_cap=100000,check_cap=0)
                self.assertEqual(denied["status"],"deferred")
                verified=prove_quotient(m,p,c,w,work_cap=100000,check_cap=2)
                self.assertEqual(verified["status"],"kernel_checked",verified)
                item=m.replay(verified["proof"])
                self.assertEqual(item["record"]["graph"],goal)
                self.assertEqual(item["evidence"]["id"],contract(goal)["id"])
                with self.assertRaises(ValueError):
                    quotient_graph(p,c,{**w,"quotients":[[],[]]})
            self.assertEqual(m.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],2)
        finally:
            m.close()

    def test_simulated_quotient_equation_replay(self):
        from unittest.mock import patch
        from remetheon.memory.mathlib_adapter import contract
        def simulated(graph,**kwargs):
            return {**contract(graph),"status":"kernel_checked"}
        with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
            self._kernel("/simulated")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_quotient_equation_replay(self):
        self._kernel(os.environ["MATHOS_MATHLIB_ROOT"])



class OperatorTraceTests(unittest.TestCase):
    def test_rank_preserves_graded_lex(self):
        from fractions import Fraction
        from itertools import product
        from mathos.research.operator_trace import leading_rank
        from mathos.research.operator_algebra import _key
        for dimension in (1,2,3):
            for degree in (0,1,4):
                monomials=sorted((m for m in product(range(degree+1),repeat=dimension)
                                  if sum(m)<=degree),key=_key)
                ranks=[leading_rank({m:Fraction(1)},dimension,degree) for m in monomials]
                self.assertEqual(ranks,sorted(set(ranks)))
                self.assertTrue(all(r>0 for r in ranks))
                self.assertEqual(leading_rank({},dimension,degree),0)
        with self.assertRaises(ValueError):
            leading_rank({(3,):Fraction(1)},1,2)

    def test_portable_trace_and_tampering(self):
        import copy
        import json
        from mathos.research.operator_algebra import OperatorAlgebraResearch,signed_polynomial
        from mathos.research.operator_ideal import certificate_from_research,reduce_operator
        from mathos.research.operator_trace import build_trace,verify_trace
        from mathos.research.persistent_operator_reduction import PersistentOperatorReduction
        m=TheoremMemory(":memory:")
        try:
            p=signed_polynomial(2,[([1,0],1),([0,1],-1)])
            research=OperatorAlgebraResearch(m,p)
            research.advance(work_cap=100000,check_cap=0,mode="discover")
            c=certificate_from_research(research)
            for op in ([[[2,0],"1","2"]],[[[1,0],"1","3"]],[]):
                denied=build_trace(p,c,op,work_cap=0)
                self.assertEqual(denied["status"],"deferred")
                report=build_trace(p,c,op,work_cap=100000)
                self.assertEqual(report["status"],"symbolic_trace_checked",report)
                trace=json.loads(json.dumps(report["trace"]))
                self.assertTrue(verify_trace(p,c,op,trace))
                self.assertEqual(trace["witness"],reduce_operator(p,c,op))
                persistent=PersistentOperatorReduction(m,p,c,op)
                result=persistent.advance(work_cap=100000,check_cap=0)
                self.assertEqual(result["witness"],trace["witness"])
                self.assertEqual(result["steps"],report["steps"])
                self.assertLessEqual(report["steps"],int(report["initial_rank_hex"],16))
                forged=copy.deepcopy(trace)
                forged["states"].insert(1,copy.deepcopy(forged["states"][0]))
                self.assertFalse(verify_trace(p,c,op,forged))
                forged=copy.deepcopy(trace)
                forged["witness"]["member"]=not forged["witness"]["member"]
                self.assertFalse(verify_trace(p,c,op,forged))
                forged=copy.deepcopy(trace)
                forged["problem"]="other"
                self.assertFalse(verify_trace(p,c,op,forged))
                if len(trace["states"])>2:
                    forged=copy.deepcopy(trace)
                    del forged["states"][1]
                    self.assertFalse(verify_trace(p,c,op,forged))
            self.assertEqual(m.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
        finally:
            m.close()



class KernelOperatorTraceTests(unittest.TestCase):
    def _inputs(self,m):
        from mathos.research.operator_algebra import OperatorAlgebraResearch,signed_polynomial
        from mathos.research.operator_ideal import certificate_from_research
        from mathos.research.operator_trace import build_trace
        p=signed_polynomial(2,[([1,0],1),([0,1],-1)])
        r=OperatorAlgebraResearch(m,p)
        r.advance(work_cap=100000,check_cap=0,mode="discover")
        c=certificate_from_research(r)
        op=[[[1,0],"1","2"]]
        report=build_trace(p,c,op,work_cap=100000)
        self.assertEqual(report["status"],"symbolic_trace_checked")
        return p,c,op,report["trace"]

    def _lifecycle(self,mathlib_root):
        import copy
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from remetheon.memory.mathlib_adapter import contract
        from mathos.research.kernel_operator_trace import (
            KernelTraceResearch,obligation_count,trace_obligation,
        )
        with TemporaryDirectory() as directory:
            path=Path(directory)/"trace.sqlite"
            m=TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                p,c,op,trace=self._inputs(m)
                count=obligation_count(trace)
                jobs=[trace_obligation(p,c,op,trace,i) for i in range(count)]
                self.assertEqual([j["kind"] for j in jobs],
                    ["conservation","rank_descent"]*(len(trace["states"])-1)
                    +["length_bound","quotient_equation"])
                self.assertEqual(jobs[0]["graph"]["nodes"][jobs[0]["graph"]["root"]]["op"],"forall")
                rank=jobs[1]["graph"]
                self.assertTrue(any(n.get("name")=="HMul.hMul" for n in rank["nodes"]))
                self.assertEqual(rank["nodes"][rank["root"]]["op"],"app")
                forged=copy.deepcopy(trace)
                forged["states"].insert(1,copy.deepcopy(forged["states"][0]))
                with self.assertRaises(ValueError):
                    trace_obligation(p,c,op,forged,0)
                with self.assertRaises(ValueError):
                    trace_obligation(p,c,op,trace,count)
                r=KernelTraceResearch(m,p,c,op,trace)
                self.assertEqual(r.advance(work_cap=0,check_cap=2)["result"]["status"],"deferred")
                denied=r.advance(work_cap=100000,check_cap=0)
                self.assertEqual(denied["result"]["reason"],"no_checker_allowance")
                self.assertEqual(m.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
                first=r.advance(work_cap=100000,check_cap=1)
                self.assertEqual(first["result"]["status"],"deferred",first)
                self.assertIsNotNone(first["pending_proof"])
                self.assertEqual(first["completed_history"],0)
                saved=r.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path,mathlib_root=mathlib_root,timeout=60)
            try:
                r=KernelTraceResearch(m,p,c,op,trace)
                self.assertEqual(r.snapshot(),saved)
                for i in range(count):
                    report=r.advance(work_cap=100000,check_cap=1 if i==0 else 2)
                    self.assertEqual(report["result"]["status"],"obligation_checked",report)
                    self.assertEqual(report["result"]["index"],i)
                    self.assertEqual(report["result"]["goal"],contract(jobs[i]["graph"])["id"])
                self.assertEqual(r.advance(work_cap=100000,check_cap=0)["result"]["status"],
                                 "historical_completion")
                self.assertEqual(r.replay_all(work_cap=100000,check_cap=count-1)["status"],"deferred")
                fresh=r.replay_all(work_cap=100000,check_cap=count)
                self.assertEqual(fresh["status"],"kernel_checked_trace_obligations",fresh)
                self.assertEqual([x["goal"] for x in fresh["obligations"]],
                                 [contract(j["graph"])["id"] for j in jobs])
                m.quarantine(fresh["obligations"][0]["proof"],"withdraw trace obligation")
                self.assertNotEqual(r.replay_all(work_cap=100000,check_cap=count)["status"],
                                    "kernel_checked_trace_obligations")
            finally:
                m.close()

    def test_zero_trace_plan(self):
        from mathos.research.operator_trace import build_trace
        from mathos.research.kernel_operator_trace import obligation_count,trace_obligation
        m=TheoremMemory(":memory:")
        try:
            p,c,_,_=self._inputs(m)
            trace=build_trace(p,c,[],work_cap=100000)["trace"]
            self.assertEqual(obligation_count(trace),2)
            self.assertEqual(trace_obligation(p,c,[],trace,0)["kind"],"length_bound")
            self.assertEqual(trace_obligation(p,c,[],trace,1)["kind"],"quotient_equation")
        finally:
            m.close()

    def test_simulated_trace_obligations(self):
        from unittest.mock import patch
        from remetheon.memory.mathlib_adapter import contract
        def simulated(graph,**kwargs):
            return {**contract(graph),"status":"kernel_checked"}
        with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
            self._lifecycle("/simulated")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_trace_obligations(self):
        self._lifecycle(os.environ["MATHOS_MATHLIB_ROOT"])



class ComposedOperatorTraceTests(unittest.TestCase):
    def _lifecycle(self,mathlib_root):
        from mathos.research.kernel_operator_trace import KernelTraceResearch,obligation_count
        from mathos.research.composed_operator_trace import compose_trace,bundle_graph
        from remetheon.memory.kernel_composition import translate
        from remetheon.memory.theorem_memory import MATHLIB_PROFILE
        from remetheon.memory.mathlib_adapter import contract
        m=TheoremMemory(":memory:",mathlib_root=mathlib_root,timeout=60)
        try:
            p,c,op,trace=KernelOperatorTraceTests()._inputs(m)
            research=KernelTraceResearch(m,p,c,op,trace)
            self.assertEqual(compose_trace(research,work_cap=100000,check_cap=10)["status"],
                             "deferred")
            count=obligation_count(trace)
            for _ in range(count):
                report=research.advance(work_cap=100000,check_cap=2)
                self.assertEqual(report["result"]["status"],"obligation_checked",report)
            ids=research.snapshot()["records"]
            distinct=len(set(ids))
            graph=bundle_graph([research._goal(i)["graph"] for i in range(count)])
            # Allow admission, but not the second full dependency replay.
            report=compose_trace(research,work_cap=100000,check_cap=distinct+1)
            self.assertEqual(report["status"],"deferred",report)
            records=list(m.exact_candidates(graph,profile=MATHLIB_PROFILE))
            self.assertEqual(len(records),1)
            proof=compose_trace(research,work_cap=100000,check_cap=distinct+1)
            self.assertEqual(proof["status"],"kernel_checked_bundle",proof)
            self.assertEqual(proof["proof"],records[0])
            self.assertEqual(proof["goal"],contract(graph)["id"])
            item=m.replay(proof["proof"])
            self.assertEqual(item["record"]["dependencies"],list(dict.fromkeys(ids)))
            self.assertEqual(item["record"]["graph"],graph)
            recipe=item["record"]["recipe"]
            inputs=[{"id":rid,"body":m._load(rid)} for rid in dict.fromkeys(ids)]
            rendered=translate(graph,recipe,inputs)
            self.assertIn("And.intro",rendered)
            wrong=bundle_graph([research._goal(i)["graph"] for i in reversed(range(count))])
            with self.assertRaises(ValueError):
                translate(wrong,recipe,inputs)
            m.quarantine(ids[0],"withdraw trace dependency")
            self.assertNotEqual(compose_trace(research,work_cap=100000,check_cap=distinct+1)
                                ["status"],"kernel_checked_bundle")
        finally:
            m.close()

    def test_simulated_composed_trace(self):
        from unittest.mock import patch
        from remetheon.memory.mathlib_adapter import contract
        def simulated(graph,**kwargs):
            # Exercise the real data-only composition renderer even with
            # a simulated kernel backend.
            if kwargs.get("composition") is not None:
                from remetheon.memory.kernel_composition import translate
                c=kwargs["composition"]
                translate(graph,c["recipe"],c["records"])
            return {**contract(graph),"status":"kernel_checked"}
        with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
            self._lifecycle("/simulated")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_composed_trace(self):
        self._lifecycle(os.environ["MATHOS_MATHLIB_ROOT"])



class RationalOperatorTraceTests(unittest.TestCase):
    def _lifecycle(self,mathlib_root):
        import copy
        from mathos.research.kernel_operator_trace import KernelTraceResearch
        from mathos.research.rational_operator_trace import (
            RationalTraceResearch,rational_obligation_count,rational_obligation,
        )
        from mathos.research.composed_operator_trace import compose_trace
        from remetheon.memory.mathlib_adapter import contract
        m=TheoremMemory(":memory:",mathlib_root=mathlib_root,timeout=60)
        try:
            p,c,op,trace=KernelOperatorTraceTests()._inputs(m)
            original=KernelTraceResearch(m,p,c,op,trace)
            rational=RationalTraceResearch(m,p,c,op,trace)
            self.assertNotEqual(original.project,rational.project)
            count=rational_obligation_count(trace)
            jobs=[rational_obligation(p,c,op,trace,i) for i in range(count)]
            self.assertEqual([j["kind"] for j in jobs],
                ["state_denominator_bridge"]*len(trace["states"])
                +["rational_conservation"]*(len(trace["states"])-1)
                +["rational_quotient_equation"])
            first=jobs[0]["graph"]
            names={n.get("name") for n in first["nodes"] if n["op"]=="const"}
            self.assertTrue({"Rat","HDiv.hDiv","HSub.hSub","Nat.cast"}<=names)
            forged=copy.deepcopy(trace)
            forged["states"].insert(1,copy.deepcopy(forged["states"][0]))
            with self.assertRaises(ValueError):
                rational_obligation(p,c,op,forged,0)
            with self.assertRaises(ValueError):
                rational_obligation(p,c,op,trace,count)
            denied=rational.advance(work_cap=100000,check_cap=1)
            self.assertEqual(denied["result"]["status"],"deferred",denied)
            self.assertIsNotNone(denied["pending_proof"])
            reopened=RationalTraceResearch(m,p,c,op,trace)
            self.assertEqual(reopened.snapshot(),rational.snapshot())
            for i in range(count):
                r=reopened.advance(work_cap=100000,check_cap=1 if i==0 else 2)
                self.assertEqual(r["result"]["status"],"obligation_checked",r)
                self.assertEqual(r["result"]["goal"],contract(jobs[i]["graph"])["id"])
            self.assertEqual(original.snapshot()["completed_history"],0)
            fresh=reopened.replay_all(work_cap=100000,check_cap=count)
            self.assertEqual(fresh["status"],"kernel_checked_trace_obligations",fresh)
            distinct=len(set(reopened.snapshot()["records"]))
            bundle=compose_trace(reopened,work_cap=100000,check_cap=2*(distinct+1))
            self.assertEqual(bundle["status"],"kernel_checked_bundle",bundle)
            self.assertEqual(bundle["obligation_count"],count)
            m.quarantine(fresh["obligations"][0]["proof"],"withdraw rational bridge")
            self.assertNotEqual(compose_trace(reopened,work_cap=100000,check_cap=2*(distinct+1))
                                ["status"],"kernel_checked_bundle")
        finally:
            m.close()

    def test_simulated_rational_trace(self):
        from unittest.mock import patch
        from remetheon.memory.mathlib_adapter import contract
        def simulated(graph,**kwargs):
            if kwargs.get("composition") is not None:
                from remetheon.memory.kernel_composition import translate
                c=kwargs["composition"]
                translate(graph,c["recipe"],c["records"])
            return {**contract(graph),"status":"kernel_checked"}
        with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
            self._lifecycle("/simulated")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_rational_trace(self):
        self._lifecycle(os.environ["MATHOS_MATHLIB_ROOT"])



class OperatorIdealHypothesisTests(unittest.TestCase):
    def _inputs(self,m,zero=False):
        from mathos.research.operator_algebra import OperatorAlgebraResearch,signed_polynomial
        from mathos.research.operator_ideal import certificate_from_research
        p=signed_polynomial(2,[] if zero else [([1,0],1),([0,1],-1)])
        research=OperatorAlgebraResearch(m,p)
        research.advance(work_cap=100000,check_cap=0,mode="discover")
        return p,certificate_from_research(research)

    def test_explicit_hypotheses_and_tampering(self):
        import copy
        from mathos.research.operator_ideal_hypotheses import (
            build_hypotheses,verify_hypotheses,hypothesis_count,
        )
        m=TheoremMemory(":memory:")
        try:
            p,c=self._inputs(m)
            self.assertEqual(build_hypotheses(p,c,work_cap=0)["status"],"deferred")
            r=build_hypotheses(p,c,work_cap=100000)
            self.assertEqual(r["status"],"symbolic_hypotheses_checked",r)
            self.assertEqual(r["rank"],2)
            self.assertEqual(r["border_count"],3)
            cert=r["certificate"]
            self.assertTrue(verify_hypotheses(p,c,cert))
            self.assertEqual(hypothesis_count(c,cert),7)
            forged=copy.deepcopy(cert)
            forged["inverse"][0]=[["0","1"] for _ in forged["inverse"][0]]
            self.assertFalse(verify_hypotheses(p,c,forged))
            forged=copy.deepcopy(cert)
            forged["border"].pop()
            self.assertFalse(verify_hypotheses(p,c,forged))
            forged=copy.deepcopy(cert)
            forged["support"].reverse()
            self.assertFalse(verify_hypotheses(p,c,forged))
            forged=copy.deepcopy(cert)
            forged["border"][0]["operator"]=cert["border"][1]["operator"]
            self.assertFalse(verify_hypotheses(p,c,forged))
            p,c=self._inputs(m,zero=True)
            z=build_hypotheses(p,c,work_cap=100000)
            self.assertEqual(z["rank"],0)
            self.assertEqual(z["border_count"],1)
            self.assertTrue(verify_hypotheses(p,c,z["certificate"]))
            self.assertEqual(z["certificate"]["border"][0]["operator"],[[[0,0],"1","1"]])
            self.assertEqual(m.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
        finally:
            m.close()

    def _lifecycle(self,root):
        from mathos.research.operator_ideal_hypotheses import (
            build_hypotheses,hypothesis_count,hypothesis_obligation,IdealHypothesisResearch,
        )
        from mathos.research.composed_operator_trace import compose_trace
        from remetheon.memory.mathlib_adapter import contract
        m=TheoremMemory(":memory:",mathlib_root=root,timeout=60)
        try:
            p,c=self._inputs(m)
            cert=build_hypotheses(p,c,work_cap=100000)["certificate"]
            count=hypothesis_count(c,cert)
            jobs=[hypothesis_obligation(p,c,cert,i) for i in range(count)]
            self.assertEqual([j["kind"] for j in jobs],
                ["generator_soundness"]*2+["border_spanning"]*3+
                ["coefficient_reconstruction"]*2)
            with self.assertRaises(ValueError):
                hypothesis_obligation(p,c,cert,count)
            r=IdealHypothesisResearch(m,p,c,cert)
            self.assertEqual(r.advance(work_cap=100000,check_cap=0)["result"]["status"],"deferred")
            first=r.advance(work_cap=100000,check_cap=1)
            self.assertEqual(first["result"]["status"],"deferred",first)
            self.assertIsNotNone(first["pending_proof"])
            reopened=IdealHypothesisResearch(m,p,c,cert)
            self.assertEqual(r.snapshot(),reopened.snapshot())
            for i in range(count):
                result=reopened.advance(work_cap=100000,check_cap=1 if i==0 else 2)
                self.assertEqual(result["result"]["status"],"obligation_checked",result)
                self.assertEqual(result["result"]["goal"],contract(jobs[i]["graph"])["id"])
            fresh=reopened.replay_all(work_cap=100000,check_cap=count)
            self.assertEqual(fresh["status"],"kernel_checked_trace_obligations",fresh)
            bundle=compose_trace(reopened,work_cap=100000,check_cap=2*(count+1))
            self.assertEqual(bundle["status"],"kernel_checked_bundle",bundle)
            m.quarantine(fresh["obligations"][-1]["proof"],"withdraw coefficient reconstruction")
            self.assertNotEqual(reopened.replay_all(work_cap=100000,check_cap=count)["status"],
                                "kernel_checked_trace_obligations")
        finally:
            m.close()

    def test_simulated_ideal_hypothesis_replay(self):
        from unittest.mock import patch
        from remetheon.memory.mathlib_adapter import contract
        def simulated(graph,**kwargs):
            if kwargs.get("composition") is not None:
                from remetheon.memory.kernel_composition import translate
                c=kwargs["composition"]
                translate(graph,c["recipe"],c["records"])
            return {**contract(graph),"status":"kernel_checked"}
        with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
            self._lifecycle("/simulated")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_ideal_hypothesis_replay(self):
        self._lifecycle(os.environ["MATHOS_MATHLIB_ROOT"])



class OperatorQuotientActionTests(unittest.TestCase):
    def _inputs(self,m,zero=False):
        from mathos.research.operator_ideal_hypotheses import build_hypotheses
        from mathos.research.operator_quotient_action import build_action
        p,c=OperatorIdealHypothesisTests()._inputs(m,zero=zero)
        h=build_hypotheses(p,c,work_cap=100000)["certificate"]
        r=build_action(p,c,h,work_cap=100000)
        self.assertEqual(r["status"],"symbolic_action_checked",r)
        return p,c,h,r["certificate"]

    def test_concrete_matrices_and_tampering(self):
        import copy
        from mathos.research.operator_quotient_action import build_action,verify_action,action_count
        m=TheoremMemory(":memory:")
        try:
            p,c,h,a=self._inputs(m)
            self.assertEqual(build_action(p,c,h,work_cap=0)["status"],"deferred")
            self.assertEqual(c["standard"],[[0,0],[0,1]])
            self.assertEqual(a["origin"],[["1","1"],["0","1"]])
            self.assertEqual(a["matrices"],[
                [[["0","1"],["0","1"]],[["-1","1"],["0","1"]]],
                [[["0","1"],["0","1"]],[["1","1"],["0","1"]]],
            ])
            self.assertEqual(action_count(p,c,h),14)
            self.assertTrue(verify_action(p,c,h,a))
            forged=copy.deepcopy(a)
            forged["matrices"][0][1][0]=["1","1"]
            self.assertFalse(verify_action(p,c,h,forged))
            forged=copy.deepcopy(a)
            forged["origin"]=[["0","1"],["1","1"]]
            self.assertFalse(verify_action(p,c,h,forged))
            forged=copy.deepcopy(a)
            forged["hypotheses"]="wrong"
            self.assertFalse(verify_action(p,c,h,forged))
            p,c,h,a=self._inputs(m,zero=True)
            self.assertEqual(a["origin"],[])
            self.assertEqual(a["matrices"],[[],[]])
            self.assertEqual(action_count(p,c,h),3)
            self.assertTrue(verify_action(p,c,h,a))
        finally:
            m.close()

    def _lifecycle(self,root):
        from mathos.research.operator_quotient_action import (
            action_count,action_obligation,QuotientActionResearch,
        )
        from mathos.research.composed_operator_trace import compose_trace
        from remetheon.memory.mathlib_adapter import contract
        m=TheoremMemory(":memory:",mathlib_root=root,timeout=60)
        try:
            p,c,h,a=self._inputs(m)
            count=action_count(p,c,h)
            jobs=[action_obligation(p,c,h,a,i) for i in range(count)]
            self.assertEqual([j["kind"] for j in jobs],
                ["generator_soundness"]*2+["border_spanning"]*3+
                ["coefficient_reconstruction"]*2+["origin_image"]+
                ["coordinate_intertwining"]*4+["coordinate_commutation"]*2)
            with self.assertRaises(ValueError):
                action_obligation(p,c,h,a,count)
            r=QuotientActionResearch(m,p,c,h,a)
            denied=r.advance(work_cap=100000,check_cap=1)
            self.assertEqual(denied["result"]["status"],"deferred",denied)
            self.assertIsNotNone(denied["pending_proof"])
            reopened=QuotientActionResearch(m,p,c,h,a)
            self.assertEqual(reopened.snapshot(),r.snapshot())
            for i in range(count):
                checked=reopened.advance(work_cap=100000,check_cap=1 if i==0 else 2)
                self.assertEqual(checked["result"]["status"],"obligation_checked",checked)
                self.assertEqual(checked["result"]["goal"],contract(jobs[i]["graph"])["id"])
            fresh=reopened.replay_all(work_cap=100000,check_cap=count)
            self.assertEqual(fresh["status"],"kernel_checked_trace_obligations",fresh)
            bundle=compose_trace(reopened,work_cap=100000,check_cap=2*(count+1))
            self.assertEqual(bundle["status"],"kernel_checked_bundle",bundle)
            m.quarantine(fresh["obligations"][-1]["proof"],"withdraw commutation")
            self.assertNotEqual(compose_trace(reopened,work_cap=100000,check_cap=2*(count+1))
                                ["status"],"kernel_checked_bundle")
        finally:
            m.close()

    def test_simulated_quotient_action(self):
        from unittest.mock import patch
        from remetheon.memory.mathlib_adapter import contract
        def simulated(graph,**kwargs):
            if kwargs.get("composition") is not None:
                from remetheon.memory.kernel_composition import translate
                c=kwargs["composition"]
                translate(graph,c["recipe"],c["records"])
            return {**contract(graph),"status":"kernel_checked"}
        with patch("remetheon.memory.mathlib_adapter.check",side_effect=simulated):
            self._lifecycle("/simulated")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_quotient_action(self):
        self._lifecycle(os.environ["MATHOS_MATHLIB_ROOT"])


if __name__=="__main__":
    unittest.main()
