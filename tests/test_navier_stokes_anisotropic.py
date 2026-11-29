import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_anisotropic as a
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_engine as ns


def pair(k,v):
    return [{"k":[sign*x for x in k],"j":0,
             "u":[[str(Q(x)),str(sign*Q(y))] for x,y in v]} for sign in (-1,1)]


def planar(A="1/10",B=1000):
    return pair((1,0,0),[(0,0),(A,0),(B,0)])+pair((0,1,0),[(A,0),(0,0),(B,0)])


class AnisotropicTests(unittest.TestCase):
    def test_full_rank_euclidean_route(self):
        u=pair((1,0,0),[(0,0),("1/10",0),(0,0)])
        u+=pair((0,1,0),[(0,0),(0,0),("1/10",0)])
        u+=pair((0,0,1),[("1/10",0),(0,0),(0,0)])
        w=a.synthesize(u,1,64,[0,1000])
        self.assertEqual(w["rank"],3)
        self.assertEqual(w["status"],"sufficient_criterion_found")
        c=w["criterion"]
        self.assertEqual(unpack(c["critical_interval"]["upper"]),Q(3,5))
        self.assertEqual(unpack(c["margin"]),Q(2,5))
        self.assertEqual(unpack(c["integrated_X1_bound"]),Q(3,2))
        self.assertTrue(a.verify_synthesis(u,1,64,[0,1000],json.loads(json.dumps(w))))
        c["margin"]=["0","1"]
        self.assertFalse(a.verify_synthesis(u,1,64,[0,1000],w))

    def test_large_passive_component(self):
        u=planar()
        w=a.synthesize(u,1)
        self.assertEqual(w["normal"],[0,0,1])
        self.assertEqual(w["rank"],2)
        c=w["criterion"]
        self.assertEqual(w["status"],"sufficient_criterion_found")
        self.assertEqual(unpack(c["weight"]),Q(3,40000))
        self.assertEqual(unpack(c["active_critical_interval"]["upper"]),Q(2,5))
        self.assertEqual(unpack(c["passive_critical_interval"]["upper"]),4000)
        self.assertEqual(unpack(c["critical_interval"]["upper"]),Q(1,2))
        self.assertEqual(unpack(c["metric"][2][2]),Q(9,1600000000))
        self.assertTrue(a.verify_criterion(u,1,[0,0,1],Q(3,40000),64,None,c))
        self.assertEqual(a.criterion(u,1)["status"],"inconclusive")
        b=a.synthesize(planar(1,1000),1)
        self.assertEqual(b["status"],"metric_template_obstructed")

    def test_noncoordinate_plane(self):
        u=pair((1,1,0),[(1,0),(-1,0),("1/10",0)])
        u+=pair((0,0,1),[(1,0),(-1,0),(0,0)])
        c=a.criterion(u,1,[1,-1,0],"1/100")
        self.assertEqual(c["normal"],[1,-1,0])
        self.assertEqual(unpack(c["metric"][0][1]),Q(9999,20000))
        self.assertEqual(unpack(c["metric"][0][0]),Q(10001,20000))
        self.assertEqual(c["status"],"critical_small_data")
        self.assertEqual(a.synthesize(u,1)["rank"],2)
        with self.assertRaises(ValueError):
            a.criterion(u,1,[1,0,0],"1/100")
        with self.assertRaises(ValueError):
            a.criterion(u,1,None,"1/100")

    def test_collinear_arbitrary_amplitude(self):
        k=10**80
        u=pair((k,2*k,0),[(2*10**100,0),(-10**100,0),(10**120,0)])
        w=a.synthesize(u,1)
        self.assertEqual(w["status"],"global_collinear_heat")
        self.assertEqual(unpack(w["heat_modes"][0]["decay_rate"]),5*k*k)
        f=local._initial(u)
        self.assertEqual(local._bilinear(f,f),{})
        self.assertTrue(a.verify_synthesis(u,1,64,None,w))
        self.assertEqual(a.synthesize([],1)["status"],"global_collinear_heat")

    def test_uncapped_precision(self):
        u=pair((1,0,0),[(0,0),("1/4","1/4"),(2,0)])
        u+=pair((0,1,0),[("1/16",0),(0,0),(2,0)])
        w=list(a.refine(u,1,bits=1))
        self.assertEqual([c["precision_bits"] for c in w],[1,2,4])
        self.assertEqual(w[-1]["status"],"sufficient_criterion_found")
        self.assertTrue(all(c["status"]=="refine_precision" for c in w[:-1]))
        lo,hi=a._root(Q(2),500)
        self.assertLess(lo*lo,2)
        self.assertGreater(hi*hi,2)
        self.assertEqual(hi-lo,Q(1,2**500))

    def test_opt_in_strategy_and_validation(self):
        u=planar()
        c=a.assess_strategy(u,1,1,[])
        self.assertEqual(c["base"]["status"],"prefix_only")
        self.assertEqual(c["status"],"global_directional")
        self.assertTrue(a.verify_strategy(u,1,1,[],c))
        c["status"]="finite_target"
        self.assertFalse(a.verify_strategy(u,1,1,[],c))
        with self.assertRaises(ValueError):
            a.synthesize([],0)
        with self.assertRaises(ValueError):
            a.synthesize([],1,0)
        with self.assertRaises(ValueError):
            a.criterion(u,1,[0,0,0],1)
        with self.assertRaises(ValueError):
            a.criterion(u,1,[0,0,1],0)


if __name__=="__main__":
    unittest.main()
