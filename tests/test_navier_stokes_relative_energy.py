import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_relative_energy as r
from mathos.research import navier_stokes_continuation as cont
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_critical as critical


def shear(a=1,j=0,k=1):
    return [{"k":[i,0,0],"j":j,"u":[[0,0],[a,0],[0,0]]} for i in (-k,k)]


class RelativeEnergyTests(unittest.TestCase):
    def test_exact_relative_energy(self):
        u,v=shear(2),shear()
        c=r.polynomial_pair(u,v,1,1)
        for key in ("initial_distance_squared","final_distance_squared",
                    "integrated_viscous_distance","residual_work"):
            self.assertEqual(unpack(c[key]),2)
        self.assertEqual(unpack(c["transport_pairing"]),0)
        self.assertEqual(unpack(c["stretching_pairing"]),0)
        e=c["envelope"]
        self.assertEqual(unpack(e["prefactor"]),4)
        self.assertEqual(unpack(e["gronwall_exponent"]),5)
        self.assertEqual(e["dyadic_exponent"],10)
        self.assertTrue(r.verify_pair(u,v,1,1,1,json.loads(json.dumps(c))))
        c["residual_work"]=["0","1"]
        self.assertFalse(r.verify_pair(u,v,1,1,1,c))

    def test_nontrivial_stretching(self):
        v=shear()
        d=[{"k":[0,i,0],"j":0,"u":[[1,0],[0,0],[0,0]]} for i in (-2,2)]
        d += [{"k":[i,2*i,0],"j":0,"u":[[0,2*i],[0,-i],[0,0]]} for i in (-1,1)]
        c=r.polynomial_pair(v+d,v,1,"1/2","2/3")
        self.assertEqual(unpack(c["transport_pairing"]),0)
        self.assertEqual(unpack(c["stretching_pairing"]),-1)
        self.assertTrue(r.verify_pair(v+d,v,1,"1/2","2/3",c))
        c=r.polynomial_pair(v,v,1,1)
        self.assertTrue(c["envelope"]["zero_error"])

    def test_residual_stability_and_zero_reference_error(self):
        initial=shear()
        v=shear()+shear(-1,1)
        c=r.residual_stability(initial,v,1,1,2)
        e=c["envelope"]
        self.assertEqual(unpack(e["initial_distance_squared"]),0)
        self.assertEqual(unpack(e["integrated_residual_difference_squared"]),Q(2,3))
        self.assertEqual(unpack(e["integrated_gradient_majorant"]),3)
        self.assertEqual(unpack(e["prefactor"]),Q(1,3))
        self.assertEqual(unpack(e["gronwall_exponent"]),8)
        self.assertTrue(r.verify_residual_stability(initial,v,1,1,2,c))
        const=[{"k":[0,0,0],"j":0,"u":[[1,0],[0,0],[0,0]]}]
        c=r.residual_stability(const,const,1,1)
        self.assertTrue(c["envelope"]["zero_error"])
        self.assertEqual(c["envelope"]["dyadic_exponent"],0)
        self.assertEqual(c["reference_residual"],[])

    def test_continuation_prefix_and_perturbation(self):
        u=shear("1/10000")
        v=local.taylor(u,1,2)
        plan=[{"approximation":v,"horizon":"1/16","radius":"1/1000","smoothing":"3/2"},
              {"approximation":[],"horizon":1,"radius":"1/1000000","smoothing":6}]
        ch=cont.chain(u,1,1,plan)
        self.assertEqual(ch["status"],"inconclusive")
        c=r.continuation_stability(u,u,1,1,plan,ch)
        self.assertEqual(c["status"],"same_data_uniqueness_on_prefix")
        self.assertEqual(unpack(c["covered_until"]),Q(1,16))
        self.assertEqual(len(c["slabs"]),1)
        self.assertTrue(c["envelope"]["zero_error"])
        self.assertTrue(r.verify_continuation(u,u,1,1,plan,ch,c))
        p=r.continuation_stability(u,[],1,1,plan,ch)
        self.assertEqual(unpack(p["envelope"]["prefactor"]),Q(1,50000000))
        self.assertEqual(p["status"],"stability_on_prefix")
        U=unpack(ch["steps"][0]["certificate"]["uniform_norm_bound"])
        self.assertLessEqual(unpack(p["envelope"]["integrated_gradient_majorant"]),U/16)
        c["covered_until"]=["1","1"]
        self.assertFalse(r.verify_continuation(u,u,1,1,plan,ch,c))
        with self.assertRaises(ValueError):
            r.continuation_stability(u,u,1,0,plan,cont.chain(u,1,0,plan))

    def test_global_critical_weak_strong(self):
        u=shear("1/100")
        ch=critical.certify(u,1,[0,1])
        c=r.global_stability(u,u,1,ch)
        self.assertEqual(c["status"],"same_data_global_uniqueness")
        self.assertTrue(c["envelope"]["zero_error"])
        p=r.global_stability(u,[],1,ch)
        self.assertEqual(unpack(p["envelope"]["integrated_gradient_majorant"]),Q(3,41))
        self.assertEqual(unpack(p["envelope"]["prefactor"]),Q(1,5000))
        self.assertEqual(unpack(p["envelope"]["gronwall_exponent"]),Q(6,41))
        self.assertTrue(r.verify_global(u,[],1,ch,p))
        p["envelope"]["dyadic_exponent"]=0
        self.assertFalse(r.verify_global(u,[],1,ch,p))
        big=shear("1/18")
        self.assertEqual(r.global_stability(big,big,1,critical.certify(big,1))["status"],
                         "inconclusive")

    def test_symbolic_large_growth_and_validation(self):
        u=shear(k=10**80)
        c=r.residual_stability(u,u,1,1)
        self.assertGreater(c["envelope"]["dyadic_exponent"],10**80)
        self.assertTrue(r.verify_residual_stability(u,u,1,1,1,c))
        self.assertEqual(r.polynomial_pair([],[],1,1)["envelope"]["dyadic_exponent"],0)
        with self.assertRaises(ValueError):
            r.residual_stability([],[],1,1,0)
        with self.assertRaises(ValueError):
            r.polynomial_pair([],[],0,1)
        with self.assertRaises(ValueError):
            r.global_stability([],[],1,{})


if __name__=="__main__":
    unittest.main()
