import unittest
from fractions import Fraction as Q
from mathos.research.analytic_intervals import unpack
from mathos.research import unbounded_local_polymer as p
from mathos.research import su2_shared_link_haar as h


class QuarticPolymerTests(unittest.TestCase):
    def test_local_criterion(self):
        def cert(n):
            points=[(i,) for i in range(n)]
            shells=[(1,[(1,[int(i in (j,j+1)) for i in range(n)])
                         for j in range(n-1)])]
            return p.criterion(points,shells,"1/10000000",1,1,2,100)
        a,b=cert(4),cert(12)
        self.assertEqual(a,b)
        self.assertEqual(a["color_count_upper"],3)
        self.assertEqual(unpack(a["marked_site_extra_factor"]),Q(3,25))
        self.assertTrue(a["kp_holds"])

    def test_deterministic_activity(self):
        c=p.activity([(0,)],[],[1],"1/10",0,[0],2)
        lo,hi=map(unpack,c["interval"])
        self.assertEqual(lo,Q(-571,6000))
        self.assertEqual(hi,Q(-19,200))
        self.assertTrue(p.verify_activity([(0,)],[],[1],"1/10",0,[0],2,c))
        self.assertFalse(p.verify_activity([(0,)],[],[1],"1/10",0,[0],2,
                                          dict(c,order=3)))

    def test_gaussian_wick_first_order(self):
        c=p.activity([(0,)],[(0,[(1,[1])])],[0],"1/100",1,[0],1)
        lo,hi=map(unpack,c["interval"])
        self.assertEqual(lo,Q(-3,50))
        self.assertGreaterEqual(hi,lo)
        self.assertLessEqual(hi,0)

    def test_two_site_and_zero(self):
        pts=[(0,),(1,)]
        shells=[(1,[(1,[1,1])])]
        c=p.activity(pts,shells,[0,0],"1/100",1,[0,1],3)
        lo,hi=map(unpack,c["interval"])
        self.assertTrue(0<=lo<=hi<=1)
        d=p.activity(pts,shells,[0,0],0,1,[0,1],2)
        self.assertEqual(list(map(unpack,d["interval"])),[0,0])
        with self.assertRaises(ValueError):
            p.activity(pts,shells,[0,0],1,1,[0,0],2)


class SharedLinkHaarTests(unittest.TestCase):
    def test_zero_and_cancellation(self):
        c=h.integrate([(1,(1,0,0,0)),(-1,(1,0,0,0))])
        self.assertEqual(list(map(unpack,c["partition_interval"])),[1,1])
        self.assertEqual(unpack(c["leading_connected_term"]),Q(-1,4))
        self.assertLess(unpack(c["induced_connected_log_interval"][1]),0)

    def test_two_staples(self):
        staples=[("1/2",(1,0,0,0)),("1/2",(1,0,0,0))]
        c=h.integrate(staples)
        self.assertEqual(unpack(c["squared_source"]),1)
        self.assertEqual(unpack(c["leading_connected_term"]),Q(1,16))
        lo,hi=map(unpack,c["log_weight_interval"])
        self.assertTrue(Q(15,128)<=lo<=hi<=Q(1,8))
        self.assertTrue(h.verify_integrate(staples,12,64,c))
        self.assertFalse(h.verify_integrate(staples,12,64,dict(c,squared_source=[0,1])))

    def test_gauge_rotation(self):
        a=h.integrate([(1,(1,0,0,0)),(2,("3/5","4/5",0,0))])
        b=h.integrate([(1,(0,0,1,0)),(2,(0,0,"3/5","-4/5"))])
        self.assertEqual(a,b)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            h.integrate([(1,(1,1,0,0))])
        with self.assertRaises(ValueError):
            h.integrate([(100,(1,0,0,0))],0)


if __name__=="__main__":
    unittest.main()
