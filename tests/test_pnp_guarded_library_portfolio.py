import unittest
from itertools import product
from remetheon.research.pnp_guarded_library_portfolio import solve,verify
from remetheon.research.pnp_guarded_paths import solve as guarded
from remetheon.research.pnp_proof_library import Index,reuse,verify_certificate
from remetheon.research.pnp_library_ablation import independent_replay,oracle
from remetheon.research.pnp_structural_kernel import Budget


def fixture():
    # First four clauses derive 1 by conditional binary contradiction.
    # The other eight clauses require 1 to expose an unsatisfiable
    # ternary cube, not a binary residual. The library knows that proof.
    a=[[1,x,y] for x,y in product((2,-2),(3,-3))]
    cube=[tuple(sorted(xs)) for xs in product((4,-4),(5,-5),(6,-6))]
    wide=[tuple(sorted((-1,)+c)) for c in cube]
    binary=[tuple(sorted(xs)) for xs in product((4,-4),(5,-5))]
    t={"n":6,"axioms":tuple([(1,)]+wide),
       "steps":tuple(cube+binary+[(4,),(-4,),()]),"edges":()}
    return a+wide,Index([t])


class TestGuardedLibraryPortfolio(unittest.TestCase):
    def test_genuine_handoff(self):
        f,index=fixture()
        verify_certificate(6,index.templates[0]["axioms"],index.templates[0]["steps"],Budget())
        self.assertFalse(oracle(6,f))
        self.assertNotEqual(guarded(6,f,Budget())["status"],"verified")
        self.assertNotEqual(reuse(6,f,index,Budget())["status"],"verified")
        self.assertNotEqual(solve(6,f,index,Budget(),cooperate=False)["status"],"verified")
        r=solve(6,f,index,Budget(),cooperate=True)
        self.assertEqual(r["status"],"verified")
        self.assertEqual(r["recipe"]["kind"],"handoff")
        self.assertTrue(independent_replay(6,f,r["proof"]))
        with self.assertRaises(ValueError):
            verify(6,f,index,{**r["recipe"],"prefix":[]},Budget())
        broken={**r["recipe"],"transfers":[(0,(1,1,2,3,4,5))]}
        with self.assertRaises(ValueError):
            verify(6,f,index,broken,Budget())

    def test_sat_twin_and_budget(self):
        f,index=fixture()
        f=f[:-1]
        self.assertTrue(oracle(6,f))
        for cooperative in (False,True):
            self.assertNotEqual(solve(6,f,index,Budget(),cooperate=cooperative)["status"],"verified")
            self.assertEqual(solve(6,f,index,Budget(max_steps=1),cooperate=cooperative)["status"],
                             "resource_exhausted")

if __name__=="__main__":
    unittest.main()
