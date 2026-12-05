import copy
import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_continuation as g
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_vorticity as vort


def shear(a):
    return [{"k":[k,0,0],"j":0,"u":[[0,0],[a,0],[0,0]]} for k in (-1,1)]


SMALL=shear("1/10000")


def step(initial,T="1/16",R="1/1000",H="3/2"):
    return {"approximation":local.taylor(initial,1,2),"horizon":T,"radius":R,"smoothing":H}


class ContinuationTests(unittest.TestCase):
    def test_small_data_and_energy(self):
        c=g.small_data(SMALL,1,2,"1/100")
        self.assertEqual(c["bound"]["status"],"global_mild_solution")
        self.assertEqual(unpack(c["bound"]["initial_norm_bound"]),Q(1,1250))
        self.assertEqual(unpack(c["bound"]["contraction_factor"]),Q(9,25))
        self.assertEqual(unpack(c["bound"]["decay_rate"]),Q(1,2))
        self.assertTrue(g.verify_small_data(SMALL,1,2,"1/100",json.loads(json.dumps(c))))
        e=g.energy_bounds(SMALL,1,2,"1/100",c)
        self.assertEqual(unpack(e["enstrophy_bound"]),Q(1,20000))
        self.assertEqual(unpack(e["integrated_viscous_dissipation_bound"]),Q(1,10000))
        self.assertTrue(g.verify_energy_bounds(SMALL,1,2,"1/100",c,e))
        e["enstrophy_bound"]=["0","1"]
        self.assertFalse(g.verify_energy_bounds(SMALL,1,2,"1/100",c,e))
        bad=g.small_data(shear(1),1,2,"1/100")
        self.assertEqual(bad["bound"]["status"],"inconclusive")
        with self.assertRaises(ValueError):
            g.energy_bounds(shear(1),1,2,"1/100",bad)

    def test_mean_zero_and_order_scope(self):
        with self.assertRaises(ValueError):
            g.small_data([{"k":[0,0,0],"j":0,"u":[[1,0],[0,0],[0,0]]}],1,0,1)
        c=g.small_data([],1,0,"1/100")
        e=g.energy_bounds([],1,0,"1/100",c)
        self.assertIsNone(e["enstrophy_bound"])
        self.assertIsNone(e["laplacian_l2_squared_bound"])
        with self.assertRaises(ValueError):
            g.small_data([],0,0,1)

    def test_chain_propagates_uncertainty(self):
        first=step(SMALL)
        endpoint=g._rows(g._endpoint(first["approximation"],Q(1,16)))
        second=step(endpoint)
        plan=[first,second]
        c=g.chain(SMALL,1,2,plan)
        self.assertEqual(c["status"],"covered")
        self.assertEqual(unpack(c["covered_until"]),Q(1,8))
        a,b=[x["certificate"] for x in c["steps"]]
        self.assertGreater(unpack(a["outgoing_error"]),0)
        self.assertEqual(b["incoming_error"],a["outgoing_error"])
        self.assertGreater(unpack(b["robust_defect"]),unpack(b["nominal"]["defect"]))
        self.assertTrue(g.verify_chain(SMALL,1,2,plan,json.loads(json.dumps(c))))
        bad=copy.deepcopy(c)
        bad["steps"][1]["certificate"]["incoming_error"]=["0","1"]
        self.assertFalse(g.verify_chain(SMALL,1,2,plan,bad))
        glued=g.global_from_chain(SMALL,1,2,plan,c,"1/100")
        self.assertEqual(glued["tail"]["status"],"global_mild_solution")
        self.assertTrue(g.verify_global_from_chain(SMALL,1,2,plan,c,"1/100",glued))

    def test_chain_tail_audit(self):
        first = step(SMALL)
        endpoint = g._rows(g._endpoint(first["approximation"], Q(1,16)))
        steps = [first, step(endpoint)]
        def audit(radius):
            return g.chain_tail_audit(SMALL, 1, 2, steps, radius)
        ok = audit("1/100")
        self.assertEqual(unpack(ok["tail_start"]), Q(1,8))
        self.assertGreater(unpack(ok["chain"]["endpoint_error"]), 0)
        for radius, condition in [("1/100000", "invariant_ball"), ("1/36", "strict_contraction")]:
            bad = audit(radius)
            self.assertEqual(bad["first_gap"], {"stage":"tail","condition":condition})
            self.assertIsNone(bad["tail_start"])
        steps[1] = step(endpoint, R="1/1000000000000")
        bad = audit("1/100")
        self.assertEqual(bad["first_gap"], {"stage":"slab","index":1,"condition":"invariant_ball"})
        self.assertEqual(unpack(bad["chain"]["covered_until"]), Q(1,16))
        self.assertIsNone(bad["tail"])

    def test_failed_slab_does_not_advance(self):
        first=step(SMALL)
        endpoint=g._rows(g._endpoint(first["approximation"],Q(1,16)))
        bad=step(endpoint,R="1/1000000000000")
        plan=[first,bad,first]
        c=g.chain(SMALL,1,2,plan)
        self.assertEqual(c["status"],"inconclusive")
        self.assertEqual(len(c["steps"]),2)
        self.assertEqual(unpack(c["covered_until"]),Q(1,16))
        self.assertTrue(g.verify_chain(SMALL,1,2,plan,c))
        with self.assertRaises(ValueError):
            g.global_from_chain(SMALL,1,2,plan,c,"1/100")

    def test_adaptive_quarter_steps(self):
        attempts=list(g.adaptive_slab([],"1/100",1,0,0,64,"1/50",48))
        self.assertEqual([a["certificate"]["status"] for a in attempts],
                         ["inconclusive","certified_slab"])
        self.assertEqual(attempts[-1]["step"]["horizon"],"16")
        with self.assertRaises(ValueError):
            list(g.adaptive_slab([],1,1,0,0,1,1,6))

    def test_full_vorticity_balance(self):
        c=vort.certify(SMALL,1,1)
        self.assertEqual(unpack(c["initial_enstrophy"]),Q(1,10**8))
        self.assertEqual(c["initial_enstrophy"],c["final_enstrophy"])
        self.assertEqual(unpack(c["viscous_dissipation"]),Q(2,10**8))
        self.assertEqual(c["viscous_dissipation"],c["defect_pairing"])
        self.assertEqual(c["stretching"],[])
        self.assertTrue(vort.verify(SMALL,1,1,c))
        # Interacting, genuinely three-dimensional modes, including imaginary
        # coefficients created by the nonlinear Taylor step.
        initial=SMALL+[
            {"k":[0,k,0],"j":0,"u":[["1/5000",0],[0,0],["1/2000",0]]}
            for k in (-1,1)
        ]+[
            {"k":[0,0,k],"j":0,"u":[["1/2000",0],["1/3000",0],[0,0]]}
            for k in (-1,1)
        ]
        v=local.taylor(initial,1,1)
        c=vort.certify(v,1,"1/16")
        self.assertTrue(c["stretching"])
        self.assertEqual(unpack(c["transport_pairing"]),0)
        self.assertTrue(vort.verify(v,1,"1/16",json.loads(json.dumps(c))))
        c["curl_residual"]=[]
        self.assertFalse(vort.verify(v,1,"1/16",c))

    def test_long_chain_and_high_order(self):
        plan=[step([],T=1,R="1/100",H=6) for _ in range(80)]
        c=g.chain([],1,100,plan)
        self.assertEqual(c["status"],"covered")
        self.assertEqual(unpack(c["covered_until"]),80)
        self.assertEqual(unpack(c["endpoint_error"]),0)
        self.assertTrue(g.verify_chain([],1,100,plan,c))
        self.assertEqual(g.small_data([],1,1000,"1/100")["bound"]["status"],"global_mild_solution")


if __name__=="__main__":
    unittest.main()
