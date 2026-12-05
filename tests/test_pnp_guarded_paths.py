import random
import unittest
from remetheon.research.pnp_guarded_paths import solve,verify_recipe,guarded_prefix,lift
from remetheon.research.pnp_library_ablation import oracle,independent_replay
from remetheon.research.pnp_structural_kernel import Budget

def control(length,sat=False):
    """Two disjoint guarded contradictory binary cycles; pure ternary input."""
    f=[]
    v=2
    for g in (1,-1):
        p=v
        v+=1
        for start,end in ((p,-p),(-p,p)):
            middle=list(range(v,v+length-1))
            v+=length-1
            seq=[start]+middle+[end]
            for a,b in zip(seq,seq[1:]):
                f.append([g,-a,b])
    return v-1,f[:-1] if sat else f


class TestGuardedPaths(unittest.TestCase):
    def test_length_parameter_and_sat_twins(self):
        for length in (2,3,8,32):
            n,f=control(length)
            r=solve(n,f,Budget())
            self.assertEqual(r["status"],"verified")
            self.assertTrue(independent_replay(n,f,r["proof"]))
            self.assertEqual(r["guard_units"],2)
            n,f=control(length,True)
            self.assertEqual(solve(n,f,Budget())["status"],"not_found")
        n,f=control(3)
        self.assertEqual(solve(n,f,Budget(),mode="plain")["status"],"not_found")
        self.assertEqual(solve(n,f,Budget(),mode="wave")["status"],"not_found")

    def test_tamper(self):
        n,f=control(3)
        records,_,_=guarded_prefix(n,f,Budget())
        self.assertEqual(len(records),2)
        with self.assertRaises(ValueError):
            lift(n,f,{**records[0],"guard":-records[0]["guard"]},Budget())
        r=solve(n,f,Budget())
        recipe={**r["recipe"],"prefix":[]}
        with self.assertRaises(ValueError):
            verify_recipe(n,f,recipe,Budget())
        self.assertEqual(solve(n,f,Budget(max_steps=1))["status"],"resource_exhausted")

    def test_random_soundness(self):
        rng=random.Random(171671)
        for _ in range(120):
            n=5
            f=[[v if rng.randrange(2) else -v for v in rng.sample(range(1,n+1),rng.randint(1,3))]
               for _ in range(18)]
            r=solve(n,f,Budget())
            if r["status"]=="verified":
                self.assertFalse(oracle(n,f))
                self.assertTrue(independent_replay(n,f,r["proof"]))

if __name__=="__main__":
    unittest.main()
