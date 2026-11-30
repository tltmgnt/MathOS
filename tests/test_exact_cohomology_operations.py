import copy
import itertools
import unittest

from mathos.memory import exact_simplicial_homology as h
from mathos.memory import exact_cohomology_rings as r
from mathos.memory import exact_cohomology_operations as o

RP2 = [(0,1,2),(0,1,3),(0,2,4),(0,3,5),(0,4,5),
       (1,2,5),(1,3,4),(1,4,5),(2,3,4),(2,3,5)]


class OperationTests(unittest.TestCase):
    def test_cup_zero_and_higher_differential(self):
        faces = h.complex_from_facets([(0,1,2,3)])
        for p,q in itertools.product(range(4),repeat=2):
            for j,da in enumerate(r._delta(faces,p)):
                for k,db in enumerate(r._delta(faces,q)):
                    a,b = 1<<j,1<<k
                    self.assertEqual(o.cup_i(faces,p,a,q,b,0),r.cup(faces,p,a,q,b))
                    for i in range(1,min(p,q)+2):
                        lhs = h._xor(r._delta(faces,p+q-i),o.cup_i(faces,p,a,q,b,i)) if p+q-i>=0 else 0
                        rhs = (o.cup_i(faces,p+1,da,q,b,i)^o.cup_i(faces,p,a,q+1,db,i)
                               ^o.cup_i(faces,p,a,q,b,i-1)^o.cup_i(faces,q,b,p,a,i-1))
                        self.assertEqual(lhs,rhs)

    def test_projective_plane_square_and_bockstein(self):
        faces = h.complex_from_facets(RP2)
        packet = o.operations(faces)
        self.assertEqual(o._apply(packet,1,1,1),1)
        self.assertEqual(packet["bockstein"][1][0]["coordinates"],1)
        self.assertEqual(o._apply(packet,2,1,1),0)
        self.assertEqual(o.verify_operations(faces,packet),packet)

    def test_wedge_and_sphere(self):
        wedge = [(0,1),(1,2),(0,2)]+list(itertools.combinations([0,3,4,5],3))
        packet = o.operations(h.complex_from_facets(wedge))
        self.assertEqual(o._apply(packet,1,1,1),0)
        self.assertEqual(packet["bockstein"][1][0]["coordinates"],0)
        self.assertEqual(o._apply(packet,2,0,1),1)

    def test_naturality_and_degeneracy(self):
        source = h.complex_from_facets([(0,1,2)])
        target = h.complex_from_facets(RP2)
        f = {0:0,1:0,2:1}
        self.assertTrue(o.verify_naturality(source,target,f,o.operations(source),
                        o.operations(target),r.pullback(source,target,f)))
        identity = {i:i for i in range(6)}
        ops = o.operations(target)
        self.assertTrue(o.verify_naturality(target,target,identity,ops,ops,r.pullback(target,target,identity)))

    def test_empty_and_discrete(self):
        self.assertEqual(o.operations(())["squares"],[])
        packet = o.operations(h.complex_from_facets([(0,),(1,)]))
        self.assertEqual(o._apply(packet,0,0,3),3)
        self.assertEqual(o._apply(packet,0,1,3),0)

    def test_tamper_and_invalid_cocycles(self):
        faces = h.complex_from_facets(RP2)
        packet = o.operations(faces)
        for field in ("squares","bockstein"):
            bad = copy.deepcopy(packet)
            witness = bad[field][1][1][0] if field=="squares" else bad[field][1][0]
            witness["coordinates"] = 0
            with self.assertRaises(ValueError):
                o.verify_operations(faces,bad)
        edge = h.complex_from_facets([(0,1)])
        with self.assertRaises(ValueError):
            o.square(edge,0,0,1)
        with self.assertRaises(ValueError):
            o.bockstein(edge,0,1)
        with self.assertRaises(ValueError):
            o.square(edge,0,-1,3)


if __name__=="__main__":
    unittest.main()
