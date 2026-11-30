import unittest
from fractions import Fraction as Q
from mathos.research.analytic_intervals import unpack
from mathos.research import local_polymer_rg as p
from mathos.research import su2_path_blocking as g


def chain(n):
    return [[1 if i in (j,j+1) else 0 for i in range(n)] for j in range(n-1)]


class LocalPolymerTests(unittest.TestCase):
    def test_covariance(self):
        pts=[(0,),(1,),(2,)]
        shell=[(1,[(1,row) for row in chain(3)])]
        self.assertEqual(p.covariance(pts,shell),[[1,1,0],[1,2,1],[0,1,1]])
        self.assertEqual(p.covariance(pts,shell+shell),[[2,2,0],[2,4,2],[0,2,2]])
        with self.assertRaises(ValueError):
            p.covariance(pts,[(0,[(1,[1,1,0])])])
        with self.assertRaises(ValueError):
            p.covariance(pts,[(1,[(-1,[1,1,0])])])

    def test_local_kp(self):
        c=p.budget(2,"1/100")
        self.assertTrue(c["kp_holds"])
        self.assertEqual(unpack(c["kp_per_site_upper"]),Q(1,7))
        self.assertFalse(p.budget(2,"1/10")["kp_holds"])

    def test_rooted_no_covariance(self):
        c=p.rooted_increment([(0,)],[],[0],"1/100",0,3)
        expected=[Q(1,100),-Q(1,20000),Q(1,3000000)]
        for pair,x in zip(c["coefficients"],expected):
            lo,hi=map(unpack,pair)
            self.assertLessEqual(lo,x)
            self.assertGreaterEqual(hi,x)
        self.assertTrue(p.verify_rooted([(0,)],[],[0],"1/100",0,3,2,48,c))
        self.assertFalse(p.verify_rooted([(0,)],[],[0],"1/100",0,3,2,48,dict(c,volume_independent_tail=False)))

    def test_locality(self):
        def cert(n):
            return p.rooted_increment([(i,) for i in range(n)],
                [(1,[(1,row) for row in chain(n)])],[0]*n,"1/100",0,2)
        a,b=cert(4),cert(10)
        self.assertEqual(a,b)
        self.assertEqual(a["local_vertices"],[0,1])
        self.assertEqual(unpack(a["tail_upper"]),Q(1,16))

    def test_zero_coupling_and_rejection(self):
        c=p.rooted_increment([(0,),(1,)],[(1,[(1,[1,1])])],[0,0],0,0,2)
        self.assertTrue(all(list(map(unpack,x))==[0,0] for x in c["coefficients"]))
        with self.assertRaises(ValueError):
            p.rooted_increment([(0,),(1,)],[(1,[(1,[1,1])])],[0,0],"1/2",0)

    def test_strip_derivative(self):
        c=p.strip_tail(2,"1/200",3,2)
        self.assertEqual(unpack(c["derivative_tail_upper"]),Q(1,4))
        with self.assertRaises(ValueError):
            p.strip_tail(2,"1/10",3,2)


class GaugeBlockingTests(unittest.TestCase):
    def test_open_path(self):
        links=[(0,1,(0,1,0,0)),(1,2,(0,0,1,0))]
        c=g.block_path([0,1,2],links,{1:(0,0,0,1),2:(0,1,0,0)})
        self.assertTrue(c["endpoint_covariance"])
        self.assertEqual(list(map(unpack,c["holonomy"])),[0,0,0,1])
        d=g.block_path([0,1,2,1,0],links)
        self.assertEqual(list(map(unpack,d["holonomy"])),[1,0,0,0])

    def test_closed_loop(self):
        links=[(0,1,(0,1,0,0)),(1,2,(0,0,1,0)),(2,0,("3/5",0,0,"4/5"))]
        c=g.block_path([0,1,2,0],links,{0:(0,1,0,0),1:(0,0,1,0)})
        self.assertEqual(unpack(c["normalized_wilson_trace"]),Q(-4,5))
        self.assertEqual(c["normalized_wilson_trace"],c["transformed_wilson_trace"])
        with self.assertRaises(ValueError):
            g.block_path([0,1],[(0,1,(1,1,0,0))])


if __name__=="__main__":
    unittest.main()
