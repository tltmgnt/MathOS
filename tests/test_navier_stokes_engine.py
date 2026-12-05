import json
import random
import unittest
from fractions import Fraction

from mathos.research.navier_stokes_engine import certify, verify, cube_modes
from mathos.research.analytic_intervals import unpack


def row(k, real, imag=(0,0,0)):
    return {"k":list(k),"u":[[a,b] for a,b in zip(real,imag)]}


def value(c, key):
    return unpack(c[key])


def field(c,key):
    return {tuple(r["k"]):tuple(tuple(unpack(x) for x in z) for z in r["u"])
            for r in c[key]}


class NavierStokesTests(unittest.TestCase):
    def test_viscous_shear_exact_energy(self):
        modes=[[1,0,0],[-1,0,0]]
        u=[row(k,(0,1,0)) for k in modes]
        c=certify(modes,u,"1/3",orders=[0,1,2,8])
        self.assertEqual(value(c,"energy"),1)
        self.assertEqual(value(c,"gradient_l2_squared"),2)
        self.assertEqual(value(c,"energy_rate"),Fraction(-2,3))
        self.assertEqual(value(c,"poincare_gap"),0)
        self.assertEqual([unpack(x) for x in c["sobolev_squared"]],[2,4,8,512])
        self.assertEqual(c["nonlinear"],[])
        self.assertEqual(c["discarded_rhs"],[])
        self.assertEqual(c["status"],"instantaneous_full_rhs_retained")
        self.assertEqual(field(c,"rhs")[(1,0,0)][1],(Fraction(-1,3),0))
        self.assertTrue(verify(modes,u,"1/3",json.loads(json.dumps(c))))
        self.assertEqual(certify(modes,u,0)["status"],"stationary_full_pde")

    def test_nonlinear_leakage_not_hidden_by_truncation(self):
        modes=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0]]
        u=[row(k,(0,1,0) if k[0] else (0,0,1)) for k in modes]
        c=certify(modes,u,0)
        self.assertEqual(c["rhs"],[])
        self.assertEqual(c["status"],"galerkin_only")
        leak=field(c,"discarded_rhs")
        self.assertEqual(len(leak),4)
        self.assertEqual(leak[(1,1,0)],((0,0),(0,0),(0,-1)))
        self.assertEqual(leak[(1,-1,0)],((0,0),(0,0),(0,1)))
        self.assertEqual(value(c,"transport_energy"),0)
        expanded=certify(cube_modes(1),u,0)
        self.assertEqual(expanded["discarded_rhs"],[])
        self.assertEqual(field(expanded,"rhs"),leak)
        self.assertEqual(expanded["status"],"instantaneous_full_rhs_retained")

    def test_pressure_projection(self):
        modes=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0]]
        u=[row(k,(0,1,0) if k[0] else (1,0,0)) for k in modes]
        c=certify(modes,u,0)
        self.assertNotEqual(c["nonlinear"],[])
        self.assertEqual(c["discarded_rhs"],[])
        self.assertEqual(c["rhs"],[])
        self.assertEqual(c["status"],"stationary_full_pde")
        p={tuple(r["k"]):tuple(unpack(x) for x in r["p"]) for r in c["pressure"]}
        self.assertEqual(p[(1,1,0)],(-1,0))
        self.assertEqual(p[(1,-1,0)],(1,0))

    def test_random_real_divergence_free_fields(self):
        rng=random.Random(471)
        modes=cube_modes(2)
        for _ in range(12):
            rows=[]
            for k in rng.sample([k for k in modes if tuple(k)> (0,0,0)],8):
                def cross(v):
                    a,b,c=k
                    x,y,z=v
                    return (b*z-c*y,c*x-a*z,a*y-b*x)
                real=cross([rng.randint(-2,2) for _ in range(3)])
                imag=cross([rng.randint(-2,2) for _ in range(3)])
                rows.extend([row(k,real,imag),row([-x for x in k],real,[-x for x in imag])])
            cert=certify(modes,rows,"2/7",orders=[0,1,5])
            self.assertEqual(value(cert,"transport_energy"),0)
            self.assertEqual(value(cert,"energy_rate"),-Fraction(2,7)*value(cert,"gradient_l2_squared"))
            self.assertGreaterEqual(value(cert,"poincare_gap"),0)
            self.assertTrue(verify(modes,rows,"2/7",cert))

    def test_mean_and_unbounded_frequency(self):
        u=[row((0,0,0),(1,2,3))]
        c=certify([[0,0,0]],u,1)
        self.assertEqual(c["status"],"stationary_full_pde")
        self.assertFalse(c["mean_zero"])
        self.assertIsNone(c["poincare_gap"])
        n=10**6
        modes=[[n,0,0],[-n,0,0]]
        u=[row(k,(0,1,0)) for k in modes]
        c=certify(modes,u,1,orders=[100])
        self.assertEqual(value(c,"gradient_l2_squared"),2*n*n)
        self.assertEqual(unpack(c["sobolev_squared"][0]),2*(1+n*n)**100)

    def test_rejection_and_tamper(self):
        modes=[[1,0,0],[-1,0,0]]
        u=[row(k,(0,1,0)) for k in modes]
        c=certify(modes,u,1)
        c["energy_rate"]=["0","1"]
        self.assertFalse(verify(modes,u,1,c))
        c=certify(modes,u,1)
        self.assertFalse(verify(modes,u,2,c))
        with self.assertRaises(ValueError):
            certify(modes,[row(k,(1,0,0)) for k in modes],1)
        with self.assertRaises(ValueError):
            certify(modes,u[:1],1)
        with self.assertRaises(ValueError):
            certify(modes[:1],u,1)
        with self.assertRaises(ValueError):
            certify(modes,u,-1)
        with self.assertRaises(ValueError):
            certify(modes,u,0.5)


if __name__=="__main__":
    unittest.main()
