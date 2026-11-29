import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_nonlocal_pressure as p
from mathos.research import navier_stokes_continuation as cont
from mathos.research import navier_stokes_continuum as local


def scalar(k,a=1,j=0):
    return {"k":list(k),"j":j,"a":[a,0]}


def pair(k,a=1,j=0):
    return [scalar(k,a,j),scalar(tuple(-x for x in k),a,j)]


def cross(a=1):
    return [{"k":[k,0,0],"j":0,"u":[[0,0],[a,0],[0,0]]} for k in (-1,1)]+[
        {"k":[0,k,0],"j":0,"u":[[a,0],[0,0],[0,0]]} for k in (-2,2)]


class NonlocalPressureTests(unittest.TestCase):
    def test_multiplier_time_cross_terms(self):
        f=pair((1,2,0))+pair((1,2,0),2,1)+[scalar((0,0,0),3)]
        c=p.multiplier(f,0,1,1,[0,1,1000])
        b=c["bounds"][0]
        self.assertEqual(unpack(b["input_squared"]),Q(53,3))
        self.assertEqual(unpack(b["output_squared"]),Q(104,75))
        self.assertTrue(p.verify_multiplier(f,0,1,1,[0,1,1000],json.loads(json.dumps(c))))
        c["output"]=[]
        self.assertFalse(p.verify_multiplier(f,0,1,1,[0,1,1000],c))

    def test_pressure_full_convolution_and_parseval(self):
        u=cross()
        c=p.pressure(u,1,1,[0,2])
        modes={tuple(r["k"]):unpack(r["a"][0]) for r in c["pressure"]}
        self.assertEqual(len(modes),4)
        self.assertEqual(modes[(1,2,0)],Q(-4,5))
        self.assertEqual(modes[(1,-2,0)],Q(4,5))
        self.assertEqual(unpack(c["bounds"][0]["pressure_squared"]),Q(64,25))
        self.assertEqual(unpack(c["bounds"][0]["tensor_squared"]),20)
        self.assertTrue(p.verify_pressure(u,1,1,[0,2],json.loads(json.dumps(c))))
        self.assertTrue(p.verify_pressure(local.taylor(u,1,2),1,"1/8",[0],
                                         p.pressure(local.taylor(u,1,2),1,"1/8",[0])))
        self.assertEqual(p.pressure([],1,1,[0])["pressure"],[])
        c["poisson_source"]=[]
        self.assertFalse(p.verify_pressure(u,1,1,[0,2],c))

    def test_high_frequency_localization(self):
        K=10**80
        f=pair((K,0,0))
        chi=pair((0,1,0))
        c=p.commutator(f,chi,0,0,1,K-1)
        self.assertEqual(unpack(c["operator_bound"]),Q(8,K))
        self.assertEqual(unpack(c["output_l2_squared"]),Q(4,(K*K+1)**2))
        self.assertTrue(p.verify_commutator(f,chi,0,0,1,K-1,c))
        # Constant multipliers commute; shifted zero output is included.
        self.assertEqual(p.commutator(f,[scalar((0,0,0),1)],0,0,1,0)["commutator"],[])
        d=p.commutator(pair((1,0,0)),pair((1,0,0)),0,0,1,0)
        self.assertEqual(unpack(d["output_l2_squared"]),4)
        with self.assertRaises(ValueError):
            p.commutator(f,chi,0,0,1,K)

    def test_replayed_pressure_uncertainty(self):
        u=cross("1/10000")
        v=local.taylor(u,1,1)
        steps=[{"approximation":v,"horizon":"1/1000","radius":"1/1000","smoothing":"1/5"},
               {"approximation":[],"horizon":1,"radius":"1/100000000","smoothing":6}]
        ch=cont.chain(u,1,1,steps)
        self.assertEqual(ch["status"],"inconclusive")
        c=p.continuation_pressure(u,1,1,steps,ch)
        self.assertEqual(len(c["slabs"]),1)
        slab=ch["steps"][0]["certificate"]
        e=2*unpack(slab["uniform_norm_bound"])*unpack(slab["outgoing_error"])
        self.assertEqual(unpack(c["slabs"][0]["uniform_pressure_error"]),e)
        self.assertEqual(unpack(c["integrated_pressure_l2_error_squared"]),e*e/1000)
        self.assertTrue(p.verify_continuation_pressure(u,1,1,steps,ch,c))
        c["covered_until"]=["1","1"]
        self.assertFalse(p.verify_continuation_pressure(u,1,1,steps,ch,c))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            p.multiplier([scalar((1,0,0))],0,0,1,[0])
        with self.assertRaises(ValueError):
            p.multiplier([],3,0,1,[0])
        with self.assertRaises(ValueError):
            p.pressure([],1,1,[-1])
        with self.assertRaises(ValueError):
            p.commutator([],pair((1,0,0),1,1),0,0,1,0)


if __name__=="__main__":
    unittest.main()
