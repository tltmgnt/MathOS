import copy
import json
import random
import unittest
from itertools import combinations
from remetheon.research import pnp_color_domain as domain
from remetheon.research import pnp_color_domain_portfolio as portfolio
from remetheon.research.pnp_coloring_repair import recognize
from remetheon.research.pnp_structural_kernel import Budget
from remetheon.research.pnp_conflict_frontier import bitset20
from remetheon.research.pnp_color_domain_external import manifest
from remetheon.research.pnp_unified_portfolio import DEFAULT_PLANS


def encode(n,edges):
    f=[]
    for i in range(n):
        a=list(range(3*i+1,3*i+4))
        f.extend([[-x,-y] for x,y in combinations(a,2)])
        f.append(a)
    for i,j in edges:
        f.extend([[-(3*i+k),-(3*j+k)] for k in (1,2,3)])
    return f


class DomainTests(unittest.TestCase):
    def test_random_exact_decisions(self):
        rng=random.Random(192712)
        for g in range(2,7):
            for _ in range(35):
                f=encode(g,[e for e in combinations(range(g),2) if rng.random()<.6])
                rng.shuffle(f)
                r=domain.attempt(3*g,f,100000,5)
                expected=bitset20(3*g,f)
                self.assertEqual(r["decision"]=="sat",expected)
                self.assertEqual(r["status"],"replayed" if expected else "no_model")
                domain.replay(3*g,f,json.loads(json.dumps(r)),100000)

    def test_unsat_and_forgery(self):
        f=encode(4,list(combinations(range(4),2)))
        r=domain.attempt(12,f,100000,5)
        self.assertEqual(r["decision"],"unknown")
        self.assertEqual(r["status"],"no_model")
        q=copy.deepcopy(r)
        q["decision"]="unsat"
        with self.assertRaises(ValueError):
            domain.replay(12,f,q,100000)
        f=encode(4,[(0,1),(1,2),(2,3),(3,0)])
        r=domain.attempt(12,f,100000,5)
        self.assertEqual(r["decision"],"sat")
        q=copy.deepcopy(r)
        q["proof"]["certificate"]=[False]*12
        with self.assertRaises(ValueError):
            domain.replay(12,f,q,100000)

    def test_recognition_and_budget(self):
        f=encode(3,[(0,1),(1,2)])
        for bad in (f[:-1],f[1:],f+[[1]],f+[[1,2,4]]):
            self.assertEqual(domain.attempt(9,bad,100000,5)["status"],"unrecognized")
        self.assertEqual(domain.attempt(9,f,1,5)["status"],"resource_exhausted")
        self.assertEqual(domain.attempt(9,f,100000,5)["decision"],"sat")

    def test_portfolio_bindings(self):
        policy={"order":[{"plan":list(p),"suggested_cap":50000} for p in DEFAULT_PLANS]}
        plan=["min_product",8]
        f=encode(22,[(i,(i+1)%22) for i in range(22)])
        for n,g in ((66,f),(2,[[1,2]])):
            r=portfolio.solve(n,g,policy,plan)
            self.assertEqual(r["decision"],"sat")
            portfolio.verify(n,g,policy,plan,json.loads(json.dumps(r)))
            q=copy.deepcopy(r)
            q["work_steps"]+=1
            with self.assertRaises(ValueError):
                portfolio.verify(n,g,policy,plan,q)

    def test_manifest(self):
        m=manifest()["cases"]
        self.assertEqual(len(m),64)
        self.assertEqual(len({c["blob"] for c in m}),64)
        self.assertEqual(sum(c["group"]=="flat_fresh" for c in m),8)


if __name__=="__main__":
    unittest.main()
