import os
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from remetheon.memory.theorem_memory import TheoremMemory, _digest
from mathos.research.operator_algebra import _encode
from mathos.research import polynomial_conservation as d
from mathos.research import continuous_invariants as c
from mathos.research import observable_closure as o
from mathos.research import lyapunov_synthesis as l
from mathos.research import unified_dynamics as u
from mathos.research.autonomous_theory import AutonomousTheory, problem


def poly(*terms):
    return _encode({tuple(m):Fraction(v) for m,v in terms})


X=poly(((1,),1))
X2=poly(((2,),1))
MAP=d.polynomial_map(1,[X])
FIELD=c.vector_field(1,[poly(((1,),-1))])
ZERO=c.vector_field(1,[[]])
LYAP=u.job("lyapunov",l.problem(FIELD,max_weight=1))
INVARIANT=u.job("continuous_invariant",ZERO)
CLOSURE=u.job("discrete_closure",o.problem(MAP,[X]))
BRIDGE=u.job("discrete_bridge",{"target":MAP,"source":MAP})
DISCRETE=u.job("discrete_invariant",MAP)


def promotion_status(event, status):
    # Discovery wraps a unified-dynamics event; only promotion lanes return
    # their status directly in the theory event's result.
    lane = event["lane"]
    return lane is not None and lane[0] == "promote" and event["result"]["status"] == status


def until(theory,predicate,limit=300,check_cap=0):
    for _ in range(limit):
        event=theory.step(work_cap=100000,check_cap=check_cap)
        if predicate(event):
            return event
    raise AssertionError("expected event not reached")


class AutonomousTheoryTests(unittest.TestCase):
    def test_restart_and_strict_stability_promotion(self):
        p=problem([LYAP],rates=["3","2","1"],powers=[1,2])
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"memory.sqlite"
            m=TheoremMemory(path)
            try:
                a=AutonomousTheory(m,p)
                before=a.snapshot()
                self.assertEqual(a.step(work_cap=0)["result"]["status"],"deferred")
                self.assertEqual(a.snapshot(),before)
                # Native discovery commits before the promotion lane runs.
                event=a.step(work_cap=100000)
                self.assertEqual(event["result"]["version"],"unified-dynamics-event/v1")
                self.assertEqual(event["result"]["status"],event["result"]["result"]["status"])
                before=a.snapshot()
                self.assertEqual(before["derived_jobs"],0)
            finally:
                m.close()
            m=TheoremMemory(path)
            try:
                a=AutonomousTheory(m,p)
                self.assertEqual(a.snapshot(),before)
                event=until(a,lambda e:promotion_status(e,"promoted"))
                self.assertEqual(len(event["result"]["new_jobs"]),2)
                self.assertEqual(a.snapshot()["derived_jobs"],2)
                jobs={j["id"]:j["job"] for j in a.jobs()}
                edges=list(a.dependencies())
                self.assertEqual(len(edges),2)
                for e in edges:
                    self.assertEqual(e["parent"],_digest(LYAP))
                    self.assertEqual(e["rule"],"lyapunov_to_strict_stability")
                    self.assertEqual(a.replay_dependency(e["parent"],e["candidate"],e["child"],
                        e["rule"],work_cap=100000)["status"],"premise_checked")
                    self.assertEqual(a.replay_dependency(e["parent"],e["candidate"],e["child"],
                        "wrong_rule",work_cap=100000)["status"],"rejected")
                    self.assertEqual(jobs[e["child"]]["kind"],"strict_stability")
                child=next(e["child"] for e in edges if jobs[e["child"]]["inputs"]["power"]==1)
                until(a,lambda e:e["lane"]==["discover",child] and
                      bool(list(a.candidates(child))))
                item=next(a.candidates(child))["certificate"]
                self.assertEqual(item["native"]["rate"],"2")
                self.assertEqual(u.verify(jobs[child],item,work_cap=100000)["status"],
                                 "strict_dissipation_checked")
                event=until(a,lambda e:promotion_status(e,"promoted")
                            and e["result"]["rule"]=="exact_decay_to_differential")
                grandchild=event["result"]["children"][0]
                edge=next(e for e in a.dependencies() if e["child"]==grandchild)
                self.assertEqual(edge["parent"],child)
                self.assertEqual(a.replay_dependency(edge["parent"],edge["candidate"],
                    edge["child"],edge["rule"],work_cap=100000)["status"],"premise_checked")
                until(a,lambda e:e["lane"]==["discover",grandchild] and
                      bool(list(a.candidates(grandchild))))
                item=next(a.candidates(grandchild))["certificate"]
                self.assertEqual(item["native"]["operator"],poly(((0,),2),((1,),1)))
                self.assertEqual(a.snapshot()["derived_jobs"],3)
            finally:
                m.close()

    def test_other_rules_and_deduplication(self):
        m=TheoremMemory(":memory:")
        try:
            a=AutonomousTheory(m,problem([INVARIANT,CLOSURE,BRIDGE],max_jobs=24))
            seen=set()
            for _ in range(180):
                e=a.step(work_cap=100000)
                if promotion_status(e,"promoted"):
                    seen.add(e["result"]["rule"])
                if len(seen)==3:
                    break
            self.assertEqual(seen,{"invariant_to_differential","closure_to_linear_invariant",
                                   "bridge_to_source_invariant"})
            edges=list(a.dependencies())
            discrete=[e for e in edges if e["rule"] in
                      ("closure_to_linear_invariant","bridge_to_source_invariant")]
            self.assertEqual({e["child"] for e in discrete},{_digest(DISCRETE)})
            self.assertEqual(sum(j["id"]==_digest(DISCRETE) for j in a.jobs()),1)
            edge=next(e for e in edges if e["rule"]=="invariant_to_differential")
            child=edge["child"]
            until(a,lambda e:e["lane"]==["discover",child] and
                  bool(list(a.candidates(child))))
            item=next(a.candidates(child))["certificate"]
            self.assertEqual(item["native"]["operator"],X)
        finally:
            m.close()

    def test_capacity_and_invalid_policy(self):
        m=TheoremMemory(":memory:")
        try:
            a=AutonomousTheory(m,problem([LYAP],max_jobs=2,powers=[1,2]))
            until(a,lambda e:promotion_status(e,"capacity_reached"))
            self.assertEqual(a.snapshot()["jobs"],1)
            self.assertEqual(list(a.dependencies()),[])
            until(a,lambda e:promotion_status(e,"capacity_reached"))
            for kwargs in ({"evidence":"unverified"},{"rates":["0"]},{"powers":[0]},
                           {"max_jobs":0},{"powers":[1,1]}):
                with self.assertRaises(ValueError):
                    problem([LYAP],**kwargs)
            with self.assertRaises(ValueError):
                problem([LYAP,LYAP])
        finally:
            m.close()

    def test_kernel_policy_zero_checker_never_promotes(self):
        m=TheoremMemory(":memory:")
        try:
            a=AutonomousTheory(m,problem([LYAP],evidence="kernel",powers=[1]))
            for _ in range(12):
                a.step(work_cap=100000,check_cap=0)
            self.assertEqual(a.snapshot()["jobs"],1)
            self.assertEqual(list(a.dependencies()),[])
        finally:
            m.close()

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_kernel_dependency_fresh_replay_and_quarantine(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        try:
            a=AutonomousTheory(m,problem([LYAP],evidence="kernel",powers=[1]))
            until(a,lambda e:promotion_status(e,"promoted"),limit=12,check_cap=40)
            edge=next(a.dependencies())
            args=[edge["parent"],edge["candidate"],edge["child"],edge["rule"]]
            checked=a.replay_dependency(*args,work_cap=100000,check_cap=40)
            self.assertEqual(checked["status"],"premise_checked",checked)
            m.quarantine(checked["native_result"]["component_proofs"][0],"withdrawn")
            self.assertNotEqual(a.replay_dependency(*args,work_cap=100000,check_cap=40)["status"],
                                "premise_checked")
            event=until(a,lambda e:e["lane"]==["discover",edge["child"]],
                        limit=12,check_cap=40)
            self.assertEqual(event["result"]["status"],"dependency_blocked")
        finally:
            m.close()


if __name__=="__main__":
    unittest.main()
