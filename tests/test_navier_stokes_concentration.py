import copy
import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_concentration as c
from mathos.research import navier_stokes_continuation as cont
from mathos.research import navier_stokes_continuum as local


def shear(k,a):
    return [{"k":[j,0,0],"j":0,"u":[[0,0],[a,0],[0,0]]} for j in (-k,k)]


class ConcentrationTests(unittest.TestCase):
    def test_sparse_dyadic_shells(self):
        k=2**120
        u=shear(1,1)+shear(k,Q(k,10))
        w=c.shells(u)
        self.assertEqual([s["level"] for s in w["shells"]],[0,120])
        self.assertEqual(unpack(w["critical_total"]),Q(11,5))
        self.assertEqual(unpack(w["shells"][1]["critical_mass"]),Q(1,5))
        self.assertTrue(c.verify_shells(u,json.loads(json.dumps(w))))
        self.assertEqual(unpack(c.tail(u,1)["high_critical"]),Q(1,5))
        self.assertEqual(c.tail_cutoff(u,"1/4")["tail"]["cutoff"],1)
        self.assertEqual(c.tail_cutoff(u,"1/5")["tail"]["cutoff"],k)
        self.assertTrue(c.verify_tail_cutoff(u,"1/5",c.tail_cutoff(u,"1/5")))
        w["shells"][1]["level"]=119
        self.assertFalse(c.verify_shells(u,w))
        self.assertEqual(c.tail_cutoff([],"1/100")["tail"]["cutoff"],0)

    def test_conditional_large_low_frequency(self):
        u=shear(1,1)
        w=c.conditional(u,1,1,"1/36",1,2,[0,1,20])
        b=w["bounds"]
        self.assertEqual(w["premise"],"uniform_high_critical_tail_unverified")
        self.assertEqual(b["status"],"conditional_bounds")
        self.assertEqual(b["low_mode_count"],26)
        self.assertEqual(unpack(b["low_velocity_squared_bound"]),312)
        self.assertEqual(unpack(b["forcing_bound"]),1872)
        self.assertEqual(unpack(b["dissipation_margin"]),Q(1,6))
        self.assertEqual(unpack(b["critical_supremum_bound"]),3746)
        self.assertEqual(unpack(b["integrated_X1_bound"]),22476)
        self.assertTrue(c.verify_conditional(u,1,1,"1/36",1,2,[0,1,20],w))
        b["integrated_X1_bound"]=["0","1"]
        self.assertFalse(c.verify_conditional(u,1,1,"1/36",1,2,[0,1,20],w))
        w=c.conditional(u,1,1,"1/18",1,2)
        self.assertEqual(w["bounds"]["status"],"inconclusive")
        self.assertIsNone(w["bounds"]["integrated_X1_bound"])

    def test_replayed_prefix_and_tail_error(self):
        u=shear(1,"1/10000")
        v=local.taylor(u,1,2)
        plan=[{"approximation":v,"horizon":"1/16","radius":"1/1000","smoothing":"3/2"},
              {"approximation":[],"horizon":1,"radius":"1/1000000","smoothing":6}]
        ch=cont.chain(u,1,2,plan)
        self.assertEqual(ch["status"],"inconclusive")
        w=c.continuation_tail(u,1,2,plan,ch,1,1,[0,2])
        self.assertEqual(w["scope"],"certified_mild_prefix_only")
        self.assertEqual(len(w["slabs"]),1)
        self.assertEqual(unpack(w["covered_until"]),Q(1,16))
        error=unpack(ch["steps"][0]["certificate"]["outgoing_error"])
        self.assertEqual(unpack(w["uniform_tail_bound"]),error/18)
        self.assertEqual(unpack(w["slabs"][0]["polynomial_tail_bound"]),0)
        self.assertTrue(c.verify_continuation_tail(u,1,2,plan,ch,1,1,[0,2],w))
        w["slabs"][0]["uncertainty_tail_bound"]=["0","1"]
        self.assertFalse(c.verify_continuation_tail(u,1,2,plan,ch,1,1,[0,2],w))
        bad=copy.deepcopy(ch)
        bad["covered_until"]=["1","1"]
        with self.assertRaises(ValueError):
            c.continuation_tail(u,1,2,plan,bad,1,1)

    def test_symbolic_parameters_and_invalid_inputs(self):
        u=shear(1,1)
        w=c.conditional(u,1,10**80,"1/36",1,10**40,[1000])
        self.assertGreater(w["bounds"]["low_mode_count"],10**240)
        self.assertTrue(c.verify_conditional(u,1,10**80,"1/36",1,10**40,[1000],w))
        with self.assertRaises(ValueError):
            c.conditional(u,1,1,0,0,1)
        with self.assertRaises(ValueError):
            c.tail(u,-1)
        with self.assertRaises(ValueError):
            c.tail_cutoff(u,0)
        with self.assertRaises(ValueError):
            c.shells([{"k":[0,0,0],"j":0,"u":[[1,0],[0,0],[0,0]]}])


if __name__=="__main__":
    unittest.main()
