import copy
import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_cascade as c
from mathos.research import navier_stokes_tail_barrier as b
from mathos.research import navier_stokes_continuation as cont
from mathos.research import navier_stokes_continuum as local


def triad(scale=1):
    rows=[]
    for k,v in [((1,0,0),[(0,0),(1,0),(0,0)]),
                ((0,2,0),[(1,0),(0,0),(0,0)]),
                ((1,2,0),[(0,2),(0,-1),(0,0)])]:
        for sign in (-1,1):
            rows.append({"k":[sign*x for x in k],"j":0,
                         "u":[[scale*a,sign*scale*z] for a,z in v]})
    return rows


def shear(amplitude):
    return [{"k":[k,0,0],"j":0,"u":[[0,0],[amplitude,0],[0,0]]}
            for k in (-1,1)]


class CascadeTests(unittest.TestCase):
    def test_exact_triad_exchange(self):
        u=triad()
        w=c.certify(u,1,1,[0,1,2,10**80])
        self.assertTrue(c.verify(u,1,1,[0,1,2,10**80],json.loads(json.dumps(w))))
        table={(r["mediator"],r["donor"],r["receiver"]):unpack(r["energy"])
               for r in w["transfers"]}
        self.assertTrue(table)
        for (p,q,k),v in table.items():
            self.assertEqual(v,-table[p,k,q])
        self.assertEqual(unpack(w["cutoff_balances"][1]["flux_to_high"]),2)
        self.assertEqual(unpack(w["cutoff_balances"][2]["flux_to_high"]),0)
        self.assertEqual(unpack(w["total"]["nonlinear_input"]),0)
        for r in w["cutoff_balances"]:
            for side in ("low","high"):
                e=r[side]
                self.assertEqual(unpack(e["final_energy"])-unpack(e["initial_energy"])
                                 +unpack(e["viscous_dissipation"]),
                                 unpack(e["nonlinear_input"])+unpack(e["residual_work"]))
        bad=copy.deepcopy(w)
        bad["cutoff_balances"][1]["flux_to_high"]=["0","1"]
        self.assertFalse(c.verify(u,1,1,[0,1,2,10**80],bad))

    def test_polynomial_time_integration(self):
        u=triad()
        v=u+[{**row,"j":1} for row in u]
        w=c.certify(v,1,1,[1])
        self.assertEqual(unpack(w["cutoff_balances"][0]["flux_to_high"]),Q(15,2))
        self.assertTrue(c.verify(v,1,1,[1],w))
        self.assertEqual(unpack(c.certify(shear(1),1,1,[1])["total"]["residual_work"]),2)

    def test_replayed_flux_uncertainty(self):
        u=triad(Q(1,10000))
        v=local.taylor(u,1,1)
        plan=[{"approximation":v,"horizon":"1/1000","radius":"1/1000","smoothing":"1/5"},
              {"approximation":[],"horizon":1,"radius":"1/100000000","smoothing":6}]
        ch=cont.chain(u,1,1,plan)
        self.assertEqual(ch["status"],"inconclusive")
        w=c.continuation_flux(u,1,1,plan,ch,[1,2])
        self.assertEqual(len(w["slabs"]),1)
        self.assertEqual(unpack(w["covered_until"]),Q(1,1000))
        self.assertTrue(c.verify_continuation_flux(u,1,1,plan,ch,[1,2],w))
        slab=ch["steps"][0]["certificate"]
        err=3*Q(1,1000)*unpack(slab["uniform_norm_bound"])**2*unpack(slab["outgoing_error"])
        self.assertEqual(unpack(w["total_uncertainty"]),err)
        for r in w["fluxes"]:
            x=unpack(r["nominal_flux"])
            self.assertEqual(list(map(unpack,r["interval"])),[x-err,x+err])
        w["total_uncertainty"]=["0","1"]
        self.assertFalse(c.verify_continuation_flux(u,1,1,plan,ch,[1,2],w))

    def test_barrier_with_energy_bound(self):
        u=shear("1/1000")
        w=b.barrier(u,1,0,"1/18")
        self.assertEqual(w["unverified_hypotheses"],[])
        self.assertTrue(w["invariant_barrier"])
        self.assertEqual(w["status"],"barrier_conditions_met")
        self.assertEqual(unpack(w["comparison_decay"]),Q(1,12))
        self.assertTrue(b.verify(u,1,0,"1/18",w))
        self.assertEqual(b.barrier(u,1,0,"1/9")["status"],"inconclusive")
        self.assertEqual(b.barrier(shear("1/18"),1,0,"1/18")["status"],"inconclusive")

    def test_conditional_and_finite_barrier(self):
        u=shear(1)
        w=b.barrier(u,1,100,"1/50",low_squared=4)
        self.assertTrue(w["invariant_barrier"])
        self.assertEqual(w["unverified_hypotheses"],["uniform_low_velocity_squared_bound"])
        self.assertTrue(b.verify(u,1,100,"1/50",w,low_squared=4))
        self.assertFalse(b.verify(u,1,100,"1/50",w))
        w=b.barrier(u,1,1,"1/50",horizon="1/1000000")
        self.assertFalse(w["invariant_barrier"])
        self.assertEqual(w["status"],"barrier_conditions_met")
        self.assertEqual(w["unverified_hypotheses"],[])
        self.assertTrue(b.verify(u,1,1,"1/50",w,horizon="1/1000000"))
        w=b.barrier(u,1,1,"1/50",low_squared=4,forcing=0)
        self.assertEqual(len(w["unverified_hypotheses"]),2)

    def test_invalid_input_and_empty_data(self):
        self.assertEqual(c.certify([],1,1,[0])["transfers"],[])
        with self.assertRaises(ValueError):
            c.certify([],1,1,[1,1])
        with self.assertRaises(ValueError):
            c.certify([],0,1,[])
        with self.assertRaises(ValueError):
            c.continuation_flux([],1,0,[],{},[0])
        with self.assertRaises(ValueError):
            b.barrier([],1,0,0)
        with self.assertRaises(ValueError):
            b.barrier([],1,0,"1/18",forcing=-1)


if __name__=="__main__":
    unittest.main()
