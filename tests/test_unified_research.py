import json
import os
from pathlib import Path
import tempfile
import unittest
from itertools import combinations
from concurrent.futures import ThreadPoolExecutor

from mathos.research import domain_router as r
from mathos.research.unified_research import UnifiedResearch,theorem_request
from mathos.research.domain_evaluation import evaluate
from remetheon.memory.theorem_memory import TheoremMemory


SPHERE=[list(t) for t in combinations(range(5),4)]
C={"n":2,"gates":[{"op":"and","args":[1,2]}],"output":3}
E={"a":0,"b":-2}
MODES=[[1,0,0],[-1,0,0]]
ROWS=[{"k":k,"u":[[0,0],[1,0],[0,0]]} for k in MODES]
GOAL={"nodes":[{"op":"nat","value":123},{"op":"eq","left":0,"right":0}],"root":1}


def examples():
    return [
        ("circuit.sat_compare",{"left":C,"right":C},"equivalent"),
        ("circuit.anf_compare",{"left":C,"right":C},"equivalent"),
        ("circuit.bounds",{"circuit":C},{"degree":2,"essential_inputs":2,"depth_lower_bound":1,"binary_gate_lower_bound":1}),
        ("zeta.enclosure",{"sigma":2,"t":0,"terms":8,"bits":32,"method":"dirichlet"},"nonzero_enclosed"),
        ("prime.count",{"n":100},25),
        ("fluid.chain_tail_audit",{"initial":[],"viscosity":1,"order":2,
                                 "steps":[],"radius":"1/100"},"global_mild_solution"),
        ("fluid.continuation_audit",{"initial":[],"viscosity":1,"order":2,
                                    "radius":"1/100","data_scope":"supplied_initial"},
         "global_mild_solution"),
        ("fluid.instantaneous",{"modes":MODES,"rows":ROWS,"viscosity":"1/3","orders":[0,1]},"instantaneous_full_rhs_retained"),
        ("elliptic.scalar",{"curve":E,"n":0,"point":[3,5]},None),
        ("elliptic.local",{"curve":E,"prime":5},0),
        ("elliptic.coefficient",{"curve":E,"factors":[[5,2]]},-5),
        ("elliptic.nontorsion",{"curve":E,"point":[3,5],"primes":[5,7,11]},"nontorsion"),
        ("ideal.membership",{"variables":1,"generators":[[[[2],1]]],"target":[[[3],1]]},"member"),
        ("cohomology.simplicial",{"facets":SPHERE},[1,0,0,1]),
        ("hodge.cycles",{"dimensions":[1],"codimension":1,"terms":[[[1],2]]},[[[1],["2","1"]]]),
        ("gauge.action",{"colors":2,"shape":[2,2],"links":[]},["0","1"]),
        ("gauge.covariance",{"colors":2,"shape":[2,2],"links":[],"gauges":[]},["0","1"]),
        ("gauge.finite_gap",{"colors":2,"shape":[4],"links":[],"delta":2},"lower_bound"),
        ("topology.manifold",{"facets":SPHERE},[5,10,10,5]),
        ("topology.sphere",{"facets":SPHERE},"sphere_via_known_poincare"),
        ("topology.move",{"facets":SPHERE,"moves":[],"target":SPHERE},SPHERE),
    ]


class UnifiedTests(unittest.TestCase):
    def test_continuation_scope_and_tampering(self):
        initial = [{"k":k,"j":0,"u":[[0,0],["1/10000",0],[0,0]]} for k in MODES]
        args = dict(initial=initial, viscosity=1, order=2, radius="1/100")
        for scope, gap in [("supplied_initial", None), ("arbitrary_mean_zero", "initial_norm")]:
            body = r.request("fluid.continuation_audit", dict(args, data_scope=scope))
            cert = r.compute(body)
            self.assertEqual(cert["first_gap"], gap)
            self.assertEqual(r.verify(body, cert)["resolved"], gap is None)
            self.assertEqual(cert["arbitrary_data_global_regularity"], "open")
            cert["steps"] = []
            self.assertIsNone(r.verify(body, cert))
        for radius, gap in [("1/100000", "invariant_ball"), ("1/36", "strict_contraction")]:
            body = r.request("fluid.continuation_audit",
                             dict(args, data_scope="supplied_initial", radius=radius))
            self.assertEqual(r.compute(body)["first_gap"], gap)

    def test_all_operations_and_external_evaluation(self):
        corpus=[{"obligation":r.request(op,args),"expected":expected}
                for op,args,expected in examples()]
        self.assertEqual(set(r.catalog()),{x["obligation"]["operation"] for x in corpus})
        results=list(evaluate(corpus))
        self.assertEqual(len({x["domain"] for x in results}),7)
        self.assertEqual([x["outcome"] for x in results],["matched"]*len(corpus))
        self.assertTrue(all(x["assurance"]=="domain_replayed_not_kernel" for x in results))
        with self.assertRaises(ValueError):
            list(evaluate([corpus[0],corpus[0]]))

    def test_contract_binding_and_tampering(self):
        a=r.request("zeta.enclosure",{"sigma":2,"t":0,"terms":8,"bits":32,"method":"dirichlet"})
        c=r.compute(a)
        b=r.request("zeta.enclosure",{**a["arguments"],"terms":16})
        self.assertIsNone(r.verify(b,c))
        a["domain"]="pnp"
        self.assertIsNone(r.verify(a,c))
        with self.assertRaises(ValueError):
            r.request("prime.count",{"n":1.5})
        with self.assertRaises(ValueError):
            r.request("unknown",{})
        body=r.request("fluid.instantaneous",{"modes":MODES,"rows":ROWS,"viscosity":1,"orders":[0]})
        cert=r.compute(body)
        cert["energy_rate"]=["0","1"]
        self.assertIsNone(r.verify(body,cert))

    def test_durable_domain_and_cross_domain_frontier(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"queue.sqlite"
            q=UnifiedResearch(path)
            body=r.request("topology.sphere",{"facets":SPHERE})
            rid=q.enqueue(body)["id"]
            self.assertEqual(q.enqueue(body)["id"],rid)
            self.assertEqual(q.work_domain("a")["status"],"staged")
            self.assertIsNone(q.domain_status(rid)["evidence"])
            q.close()
            q=UnifiedResearch(path)
            accepted=q.accept_domain()
            eid=accepted["evidence"]
            self.assertEqual(accepted["status"],"verified")
            self.assertEqual(q.replay_domain(eid)["observation"],"sphere_via_known_poincare")
            children=q.expand(eid)
            self.assertEqual(q.expand(eid),children)
            self.assertEqual(len(children),1)
            events=list(q.run_domain("b"))
            self.assertEqual(events[-1]["status"],"verified")
            self.assertEqual(q.replay_domain(events[-1]["evidence"])["observation"],[1,0,0,1])
            q.quarantine_domain(eid,"withdrawal")
            self.assertEqual(q.domain_status(rid)["status"],"verification_deferred")
            with self.assertRaises(ValueError):
                q.expand(eid)
            # Independently verified child does not logically depend on parent.
            self.assertEqual(q.domain_status(children[0])["status"],"verified")
            q.close()

    def test_lease_fencing_and_parallel_claims(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"queue.sqlite"
            now=[100]
            q=UnifiedResearch(path,clock=lambda:now[0])
            ids=[q.enqueue(r.request("prime.count",{"n":i}))["id"] for i in range(24)]
            def claim(i):
                a=UnifiedResearch(path,clock=lambda:now[0])
                try:
                    return a.claim_domain(str(i),lease=10)
                finally:
                    a.close()
            with ThreadPoolExecutor(max_workers=6) as pool:
                tasks=list(pool.map(claim,range(24)))
            self.assertEqual({x["id"] for x in tasks},set(ids))
            self.assertIsNone(q.claim_domain("empty"))
            now[0]=111
            new=q.claim_domain("recover")
            old=next(x for x in tasks if x["id"]==new["id"])
            with self.assertRaises(ValueError):
                q.report_domain(old,r.compute(old["body"]))
            q.report_domain(new,{"count":999})
            self.assertEqual(q.accept_domain()["status"],"rejected")
            q.retry_domain(new["id"])
            q.close()

    def test_inconclusive_is_not_a_solved_benchmark(self):
        body=r.request("zeta.enclosure",{"sigma":1,"t":0,"terms":2,"bits":24,"method":"eta"})
        e=r.verify(body,r.compute(body))
        self.assertFalse(e["resolved"])
        self.assertEqual(list(evaluate([{"obligation":body,"expected":"denominator_unresolved"}]))[0]["outcome"],"unresolved")

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_formal_queue_remains_separate(self):
        q=UnifiedResearch(":memory:")
        a,b=TheoremMemory(":memory:"),TheoremMemory(":memory:")
        job=q.enqueue(theorem_request(GOAL,method="tactic:reflexivity"))
        self.assertEqual(job["kind"],"theorem")
        self.assertIsNone(q.claim_domain("domain"))
        self.assertEqual(q.work_theorem("lean",a)["status"],"candidate")
        self.assertEqual(q.accept_next(b)["status"],"proved")
        self.assertEqual(q.status(job["id"],memory=b)["status"],"proved")
        self.assertEqual(q.db.execute("SELECT COUNT(*) FROM domain_evidence").fetchone()[0],0)
        q.close()
        a.close()
        b.close()


if __name__=="__main__":
    unittest.main()
