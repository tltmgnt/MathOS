import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_lyapunov as l
from mathos.research import navier_stokes_interactions as g


def mean(a=1):
    return [{"k":[0,0,0],"j":0,"u":[[a,0],[0,0],[0,0]]}]


def shear(a=1,k=1,phase=False):
    return [{"k":[i*k,0,0],"j":0,
             "u":[[0,0],[0,str(i*Q(a))] if phase else [a,0],[0,0]]}
            for i in (-1,1)]


def perturb(a=1):
    return [{"k":[0,i*2,0],"j":0,"u":[[a,0],[0,0],[0,0]]} for i in (-1,1)]


def basis():
    return [mean(),shear(),shear(phase=True)]


class LyapunovTests(unittest.TestCase):
    def test_non_heat_reference_and_time_metric(self):
        v=mean(10**100)+shear()
        self.assertEqual(g.heat_orbit(v,1)["status"],"heat_ansatz_refuted")
        c=l.lyapunov(basis(),v,1)
        self.assertEqual(c["status"],"global_lyapunov")
        m=c["metric"]
        self.assertEqual([[unpack(x) for x in row] for row in m["gram"]],
                         [[0,0,0],[0,2,0],[0,0,2]])
        self.assertEqual(m["cubic_obstruction"],[])
        self.assertEqual(unpack(m["time_metric_exponential_rate"]),2)
        self.assertEqual(unpack(m["initial_quadratic_value"]),2)
        self.assertEqual(unpack(m["reference_integrated_Y0_squared_upper"]),2)
        self.assertTrue(l.verify_lyapunov(basis(),v,1,0,json.loads(json.dumps(c))))
        m["time_metric_exponential_rate"]=["0","1"]
        self.assertFalse(l.verify_lyapunov(basis(),v,1,0,c))

    def test_global_perturbation_around_nonlinear_ode(self):
        v=mean(10**100)+shear()
        u=v+perturb("1/1048576")
        c=l.perturbation(u,basis(),v,1)
        self.assertEqual(c["status"],"global_invariant_perturbation")
        self.assertEqual(unpack(c["initial_critical_distance"]["upper"]),Q(1,2**20))
        self.assertEqual(c["envelope"]["dyadic_exponent"],16)
        self.assertTrue(l.verify_perturbation(u,basis(),v,1,0,None,64,None,c))
        self.assertEqual(l.perturbation(v+perturb("1/131072"),basis(),v,1)["status"],"inconclusive")
        self.assertEqual(unpack(l.perturbation(v,basis(),v,1)["envelope"]["perturbation_integrated_Y1_bound"]),0)
        with self.assertRaises(ValueError):
            l.perturbation(shear(),basis(),v,1)

    def test_metric_selection_multiple_shells(self):
        b=basis()+[shear(k=2),shear(k=2,phase=True)]
        v=mean()+shear()+shear("1/100",2)
        c=l.discover(v,b,v,1,[0,1])
        self.assertEqual(c["status"],"sufficient_criterion_found")
        self.assertEqual(c["selected"],1)
        a,z=c["attempts"]
        self.assertEqual(unpack(a["envelope"]["reference_integral_upper"]),Q(10001,4000))
        self.assertEqual(unpack(z["envelope"]["reference_integral_upper"]),Q(42517,20000))
        self.assertTrue(l.verify_discovery(v,b,v,1,[0,1],None,64,None,c))
        c["selected"]=0
        self.assertFalse(l.verify_discovery(v,b,v,1,[0,1],None,64,None,c))

    def test_projection_discovery_and_mean_mismatch(self):
        u=mean(3)+shear()+perturb("1/1048576")
        p=l.project_reference(u,basis(),1)
        self.assertEqual(p["status"],"projected_reference")
        self.assertEqual(list(map(unpack,p["coordinates"])),[3,1,0])
        self.assertEqual(unpack(p["distance_squared"]),Q(2,2**40))
        self.assertTrue(l.verify_projection(u,basis(),1,p))
        c=l.discover_projected(u,basis(),1,[0,1])
        self.assertEqual(c["status"],"sufficient_criterion_found")
        self.assertTrue(l.verify_projected(u,basis(),1,[0,1],None,64,None,c))
        self.assertEqual(l.project_reference(u,[shear()],1)["status"],"mean_incompatible")
        p["coordinates"][0]=["0","1"]
        self.assertFalse(l.verify_projection(u,basis(),1,p))

    def test_obstructed_span_and_zero_dimension(self):
        b=[mean(),shear()]
        v=mean()+shear()
        self.assertEqual(l.lyapunov(b,v,1)["status"],"span_obstructed")
        self.assertEqual(l.perturbation(v,b,v,1)["status"],"reference_or_metric_obstructed")
        self.assertEqual(l.project_reference(v,b,1)["status"],"span_obstructed")
        c=l.lyapunov([],[],1)
        self.assertEqual(c["status"],"global_lyapunov")
        self.assertEqual(unpack(c["metric"]["reference_integrated_Y0_squared_upper"]),0)
        self.assertEqual(l.perturbation([],[],[],1)["status"],"global_invariant_perturbation")
        self.assertEqual(l.lyapunov([mean()],mean(10**100),1)["status"],"global_lyapunov")

    def test_sparse_growth_and_lazy_search(self):
        v=shear(10**100,10**80)
        c=l.perturbation(v,[v],v,1,30,bits=500,orders=[0,1000])
        self.assertEqual(c["status"],"global_invariant_perturbation")
        self.assertEqual(unpack(c["envelope"]["reference_integral_upper"]),2*10**40)
        self.assertEqual(c["envelope"]["dyadic_exponent"],16*10**40)
        self.assertTrue(l.verify_perturbation(v,[v],v,1,30,None,500,[0,1000],c))
        v=mean()+shear()
        it=l.refine(v+perturb("1/1048576"),basis(),v,1)
        self.assertEqual(next(it)["status"],"global_invariant_perturbation")
        with self.assertRaises(StopIteration):
            next(it)
        with self.assertRaises(ValueError):
            l.lyapunov([],[],1,-1)
        with self.assertRaises(ValueError):
            l.perturbation([],[],[],1,radius=1)


if __name__=="__main__":
    unittest.main()
