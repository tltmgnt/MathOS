import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_multiscale as m
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_continuation as cont


def triad():
    rows=[]
    for k,v in [((1,0,0),[(0,0),(1,0),(0,0)]),
                ((0,2,0),[(1,0),(0,0),(0,0)]),
                ((1,2,0),[(0,2),(0,-1),(0,0)])]:
        for sign in (-1,1):
            rows.append({"k":[sign*x for x in k],"j":0,
                         "u":[[a,sign*z] for a,z in v]})
    return rows


def shear(a):
    return [{"k":[k,0,0],"j":0,"u":[[0,0],[a,0],[0,0]]}
            for k in (-1,1)]


def plan(u):
    v=local.taylor(u,1,2)
    return [{"approximation":v,"horizon":"1/16","radius":"1/1000","smoothing":"3/2"},
            {"approximation":[],"horizon":1,"radius":"1/1000000000","smoothing":6}]


class MultiscaleTests(unittest.TestCase):
    def test_covariance_and_nonzero_transfer(self):
        u=triad()
        v=u+[{**row,"j":1} for row in u]
        d=3
        cuts=[0,2,3,5,6,10**80]
        c=m.certify(v,1,1,d,cuts)
        self.assertEqual(unpack(c["scaled"]["horizon"]),Q(1,9))
        self.assertTrue(c["original_residual"])
        self.assertEqual([r["original_cutoff"] for r in c["critical_tail_bounds"]],
                         [n//d for n in cuts])
        self.assertNotEqual(unpack(c["scaled"]["cutoff_balances"][2]["flux_to_high"]),0)
        for key in c["original"]["total"]:
            self.assertEqual(unpack(c["scaled"]["total"][key]),9*unpack(c["original"]["total"][key]))
        self.assertTrue(m.verify(v,1,1,d,cuts,json.loads(json.dumps(c))))
        self.assertEqual(local._read(m.inverse_rescale(m.rescale(v,d),d)),local._read(v))
        c["scaled_residual"]=[]
        self.assertFalse(m.verify(v,1,1,d,cuts,c))

    def test_large_integer_scaling(self):
        u=shear("1/100")
        v=local.taylor(u,1,12)
        d=2**120
        c=m.certify(v,1,"1/10",d,[d-1,d])
        self.assertEqual(unpack(c["scaled"]["horizon"]),Q(1,10*d*d))
        self.assertGreater(unpack(c["critical_tail_bounds"][0]["critical_polynomial_tail_bound"]),0)
        self.assertEqual(unpack(c["critical_tail_bounds"][1]["critical_polynomial_tail_bound"]),0)
        self.assertTrue(m.verify(v,1,"1/10",d,[d-1,d],c))
        self.assertEqual(local._read(m.inverse_rescale(m.rescale(v,d),d)),local._read(v))

    def test_transport_successful_and_failed_slabs(self):
        u=shear("1/10000")
        steps=plan(u)
        c=cont.chain(u,1,0,steps)
        self.assertEqual(c["status"],"inconclusive")
        self.assertEqual(len(c["steps"]),2)
        d=2**20
        w=m.rescale_chain(u,1,steps,c,d)
        self.assertEqual(w["scaled"]["status"],"inconclusive")
        self.assertEqual(unpack(w["scaled"]["covered_until"]),Q(1,16*d*d))
        self.assertEqual(unpack(w["scaled"]["endpoint_error"]),d*unpack(c["endpoint_error"]))
        self.assertTrue(m.verify_rescaled_chain(u,1,steps,c,d,w))
        w["scaled"]["covered_until"]=["0","1"]
        self.assertFalse(m.verify_rescaled_chain(u,1,steps,c,d,w))
        c=cont.chain(u,1,0,steps[:1])
        self.assertEqual(m.rescale_chain(u,1,steps[:1],c,3)["scaled"]["status"],"covered")

    def test_recurrence_exclusion(self):
        u=shear("1/10000")
        steps=plan(u)
        c=cont.chain(u,1,1,steps)
        w=m.recurrence_gap(u,1,1,steps,c,0,1,2,"1/10000")
        self.assertEqual(w["status"],"recurrence_excluded")
        self.assertEqual(unpack(w["energy_gap_lower"]),Q(1,10000))
        self.assertTrue(w["geometric_exclusion"])
        self.assertTrue(m.verify_recurrence_gap(u,1,1,steps,c,0,1,2,"1/10000",w))
        with self.assertRaises(ValueError):
            m.recurrence_gap(u,1,1,steps,c,0,2,2,0)
        with self.assertRaises(ValueError):
            m.recurrence_gap(u,1,1,steps,c,0,1,2,1)
        w["energy_gap_lower"]=["1","1"]
        self.assertFalse(m.verify_recurrence_gap(u,1,1,steps,c,0,1,2,"1/10000",w))

    def test_empty_and_malformed(self):
        steps=plan([])[:1]
        c=cont.chain([],1,1,steps)
        self.assertEqual(m.recurrence_gap([],1,1,steps,c,0,1,3,0)["status"],"inconclusive")
        with self.assertRaises(ValueError):
            m.inverse_rescale(shear(1),2)
        with self.assertRaises(ValueError):
            m.rescale([],0)
        with self.assertRaises(ValueError):
            m.certify([],1,1,2,[1,1])
        with self.assertRaises(ValueError):
            m.rescale_chain([],1,steps,c,2)


if __name__=="__main__":
    unittest.main()
