import copy
import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_critical as c
from mathos.research import navier_stokes_continuation as cont
from mathos.research import navier_stokes_continuum as local


def shear(k,a):
    return [{"k":[j,0,0],"j":0,"u":[[0,0],[a,0],[0,0]]} for j in (-k,k)]


class CriticalTests(unittest.TestCase):
    def test_scaling_and_high_frequency_smallness(self):
        u=shear(1,"1/100")
        d=c.dilate(u,10**8)
        orders=[-3,-1,0,1,2]
        s=c.scaling(u,10**8,orders)
        self.assertTrue(c.verify_scaling(u,10**8,orders,json.loads(json.dumps(s))))
        self.assertEqual(s["original"]["norms"][1],s["dilated"]["norms"][1])
        self.assertEqual(unpack(s["dilated"]["norms"][2]),2*10**6)
        w=c.certify(d,1,[0,2])
        self.assertEqual(w["criterion"]["status"],"critical_small_data")
        self.assertTrue(c.verify(d,1,[0,2],w))
        self.assertEqual(unpack(w["criterion"]["initial_critical_norm"]),Q(1,50))

    def test_strict_threshold_and_integrals(self):
        u=shear(1,"1/100")
        w=c.certify(u,1,[0,1,2])
        a=w["criterion"]
        self.assertEqual(unpack(a["dissipation_margin"]),Q(41,150))
        self.assertEqual(unpack(a["integrated_X1_bound"]),Q(3,41))
        self.assertEqual(unpack(a["integrated_X0_squared_bound"]),Q(3,2050))
        self.assertEqual(unpack(w["higher_order_bounds"][0]["gronwall_exponent"]),Q(81,1025))
        bad=copy.deepcopy(w)
        bad["higher_order_bounds"][0]["dyadic_growth_exponent"]=0
        self.assertFalse(c.verify(u,1,[0,1,2],bad))
        for amplitude in ("1/18","1/10"):
            a=c.certify(shear(1,amplitude),1)["criterion"]
            self.assertEqual(a["status"],"inconclusive")
            self.assertIsNone(a["integrated_X1_bound"])

    def test_nonlinear_diagnostic(self):
        u=shear(1,"1/100")+[
            {"k":[0,k,0],"j":0,"u":[["1/200",0],[0,0],["1/300",0]]}
            for k in (-2,2)]
        w=c.instantaneous(u,1)
        self.assertTrue(w["nonlinear"])
        self.assertGreater(unpack(w["critical_nonlinear_norm"]),0)
        self.assertLess(unpack(w["critical_upper_derivative"]),0)
        self.assertTrue(c.verify_instantaneous(u,1,w))
        w["nonlinear"]=[]
        self.assertFalse(c.verify_instantaneous(u,1,w))

    def test_continuation_integrals_and_failed_prefix(self):
        u=shear(1,"1/10000")
        v=local.taylor(u,1,2)
        plan=[{"approximation":v,"horizon":"1/16","radius":"1/1000","smoothing":"3/2"},
              {"approximation":[],"horizon":1,"radius":"1/1000000","smoothing":6}]
        w=cont.chain(u,1,2,plan)
        self.assertEqual(w["status"],"inconclusive")
        d=c.continuation_integrals(u,1,2,plan,w)
        U=unpack(w["steps"][0]["certificate"]["uniform_norm_bound"])
        self.assertEqual(unpack(d["covered_until"]),Q(1,16))
        self.assertEqual(unpack(d["velocity_L2t_Linfx_squared_bound"]),U*U/16)
        self.assertEqual(unpack(d["vorticity_L1t_Linfx_bound"]),U/16)
        self.assertTrue(c.verify_continuation_integrals(u,1,2,plan,w,d))
        w["covered_until"]=["1","1"]
        with self.assertRaises(ValueError):
            c.continuation_integrals(u,1,2,plan,w)
        w=cont.chain(u,1,0,[])
        self.assertIsNone(c.continuation_integrals(u,1,0,[],w)["vorticity_L1t_Linfx_bound"])

    def test_symbolic_high_order_and_validation(self):
        u=shear(1,"1/100")
        w=c.certify(u,1,[1000])
        self.assertGreater(w["higher_order_bounds"][0]["dyadic_growth_exponent"],10**500)
        self.assertTrue(c.verify(u,1,[1000],w))
        w=c.certify([],1,[1000])
        self.assertEqual(w["higher_order_bounds"][0]["dyadic_growth_exponent"],0)
        with self.assertRaises(ValueError):
            c.certify(u,0)
        with self.assertRaises(ValueError):
            c.certify(u,1,[-1])
        with self.assertRaises(ValueError):
            c.certify([{"k":[0,0,0],"j":0,"u":[[1,0],[0,0],[0,0]]}],1)
        with self.assertRaises(ValueError):
            c.dilate(u,0)


if __name__=="__main__":
    unittest.main()
