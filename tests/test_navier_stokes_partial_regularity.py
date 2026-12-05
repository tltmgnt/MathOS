import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_partial_regularity as r
from mathos.research import navier_stokes_localized as l


def monomial(a,t=0,x=0,y=0,z=0):
    return {"powers":[t,x,y,z],"coefficient":a}


CENTER=[0,0,0,0]


class PartialRegularityTests(unittest.TestCase):
    def test_constant_and_threshold_scope(self):
        u=[[monomial("1/8")],[],[]]
        c=r.quantities(u,[],1,1,CENTER)
        self.assertEqual(c["solution_scope"],"exact_smooth_polynomial")
        self.assertEqual(unpack(c["C_upper"]),Q(1,64))
        self.assertEqual(unpack(c["D_upper"]),0)
        self.assertEqual(unpack(c["A_upper"]),Q(1,8))
        self.assertEqual(unpack(c["E_upper"]),0)
        self.assertTrue(r.verify_quantities(u,[],1,1,CENTER,64,json.loads(json.dumps(c))))
        w=r.threshold(u,[],1,1,CENTER,"1/50")
        self.assertEqual(w["status"],"conditional_threshold_met")
        self.assertEqual(len(w["unverified_premises"]),1)
        self.assertTrue(r.verify_threshold(u,[],1,1,CENTER,"1/50",w))
        self.assertEqual(r.threshold(u,[],1,1,CENTER,"1/64")["status"],"inconclusive")
        w["unverified_premises"]=[]
        self.assertFalse(r.verify_threshold(u,[],1,1,CENTER,"1/50",w))

    def test_pressure_gauge_and_outward_roots(self):
        u=[[monomial(1,t=1)],[],[]]
        p=[monomial(-1,x=1),monomial(100,t=2)]
        c=r.quantities(u,p,1,1,CENTER,20)
        self.assertEqual(c["solution_scope"],"exact_smooth_polynomial")
        self.assertEqual(unpack(c["C_squared_majorant"]),Q(64,15))
        self.assertEqual(unpack(c["D_fourth_majorant"]),Q(4096,27))
        self.assertGreaterEqual(unpack(c["C_upper"])**2,Q(64,15))
        self.assertGreaterEqual(unpack(c["D_upper"])**4,Q(4096,27))
        d=r.quantities(u,p[:1],1,1,CENTER,20)
        for key in ("C_upper","D_upper","A_upper","E_upper"):
            self.assertEqual(c[key],d[key])
        self.assertLessEqual(unpack(r.quantities(u,p,1,1,CENTER,100)["combined_upper"]),
                             unpack(c["combined_upper"]))
        c["D_upper"]=["0","1"]
        self.assertFalse(r.verify_quantities(u,p,1,1,CENTER,20,c))

    def test_normalized_zoom_and_viscosity(self):
        u=[[monomial(2,t=1,y=2)],[],[]]
        p=[monomial(3,x=1,y=1)]
        center=["1/3","-1/2","2/3",4]
        d=Q(1,17)
        v,q=l.zoom(u,p,center,d)
        c=r.quantities(u,p,"2/3","1/2",center,40)
        w=r.quantities(v,q,"2/3",Q(1,2)/d,CENTER,40)
        for key in ("normalized_residual","unit_pressure_gauge","C_upper","D_upper",
                    "A_upper","E_upper","velocity_L2_moment","velocity_L4_moment","pressure_L2_moment"):
            self.assertEqual(c[key],w[key])
        self.assertEqual(c["solution_scope"],"polynomial_candidate_only")
        check=r.threshold(u,p,"2/3","1/2",center,10**10)
        self.assertIn("candidate_is_a_suitable_weak_solution",check["unverified_premises"])
        self.assertEqual(check["status"],"candidate_only_threshold_met")
        a=r.quantities([[monomial(1)],[],[]],[],2,1,CENTER)
        self.assertEqual(unpack(a["C_upper"]),1)

    def test_comparison_premises(self):
        u=[[],[],[]]
        c=r.threshold(u,[],1,1,CENTER,"1/10",velocity_error_c="1/100",pressure_error_d="1/100")
        self.assertEqual(c["status"],"conditional_threshold_met")
        self.assertGreaterEqual(len(c["unverified_premises"]),3)
        self.assertEqual(unpack(c["combined_upper"]),Q(3,50))
        self.assertTrue(r.verify_threshold(u,[],1,1,CENTER,"1/10",c,
                                         velocity_error_c="1/100",pressure_error_d="1/100"))
        self.assertFalse(r.verify_threshold(u,[],1,1,CENTER,"1/10",c))
        with self.assertRaises(ValueError):
            r.threshold(u,[],1,1,CENTER,1,velocity_error_c=0)

    def test_disjoint_dissipation_count(self):
        u=[[monomial(1,y=1)],[],[]]
        centers=[[0,0,0,0],[0,4,0,0],[-2,0,0,0]]
        c=r.dissipation_cover(u,2,2,centers,32)
        self.assertEqual(list(map(unpack,c["physical_dissipation_masses"])),[128]*3)
        self.assertEqual(c["threshold_count"],3)
        self.assertEqual(c["budget"]["maximum_disjoint_count"],3)
        self.assertTrue(r.verify_cover(u,2,2,centers,32,json.loads(json.dumps(c))))
        self.assertEqual(r.dissipation_cover(u,2,2,[],32)["threshold_count"],0)
        with self.assertRaises(ValueError):
            r.dissipation_cover(u,2,2,[[0,0,0,0],[0,3,0,0]],32)
        self.assertEqual(r.budget(1,1,Q(1,10**100),Q(1,10**100))["maximum_disjoint_count"],10**200)

    def test_precision_and_input_validation(self):
        x=Q(2)
        y=r._root_upper(x,500)
        self.assertGreaterEqual(y*y,x)
        self.assertLess((y-Q(1,2**500))**2,x)
        u=[[monomial(1,y=70)],[],[]]
        c=r.quantities(u,[],1,Q(1,10**40),CENTER,200)
        self.assertTrue(r.verify_quantities(u,[],1,Q(1,10**40),CENTER,200,c))
        with self.assertRaises(ValueError):
            r.quantities(u,[],0,1,CENTER)
        with self.assertRaises(ValueError):
            r.quantities(u,[],1,1,CENTER,0)
        with self.assertRaises(ValueError):
            r.budget(-1,1,1,1)
        with self.assertRaises(ValueError):
            r.quantities([[monomial(1,x=1)],[],[]],[],1,1,CENTER)


if __name__=="__main__":
    unittest.main()
