import copy
from fractions import Fraction
import itertools
import unittest

from mathos.research import product_topology as pt
from mathos.research import simplicial_transport as st
from mathos.research.analytic_intervals import unpack


CIRCLE=[[0,1],[1,2],[0,2]]
DISK=[[0,1,2]]


class InfiniteTopologyTests(unittest.TestCase):
    def test_net_and_prefix_witness(self):
        net=pt.cube_net(1,"1/8")
        n=net["dimension"]
        for x in (-1,Fraction(1,3),0,1):
            prefix=[x]*n
            c=pt.locate_prefix(1,"1/8",prefix,net)
            self.assertTrue(pt.verify_location(1,"1/8",prefix,net,c))
            self.assertLess(unpack(c["distance_upper_bound"]),Fraction(1,8))
            self.assertTrue(all(abs(unpack(y))<=1 for y in c["center_prefix"]))
            bad=copy.deepcopy(c)
            bad["distance_upper_bound"]=["0","1"]
            self.assertFalse(pt.verify_location(1,"1/8",prefix,net,bad))
        self.assertFalse(pt.verify_net(2,"1/8",net))
        with self.assertRaises(ValueError):
            pt.locate_prefix(1,"1/8",[2]*n,net)

    def test_large_net_and_degenerate_cube(self):
        c=pt.cube_net(10**100,"1/100")
        first=next(pt.centers(10**100,"1/100",c))
        self.assertTrue(all(unpack(x)==-10**100 for x in first))
        z=pt.cube_net(0,"1/100")
        self.assertEqual(len(list(pt.centers(0,"1/100",z))),1)
        n=pt.cube_net(1,Fraction(1,2**2000))
        self.assertGreater(n["dimension"],2000)

    def test_cylinder_and_weakstar(self):
        c=pt.cylinder_modulus([0,100,7],2)
        self.assertEqual(c["index"],99)
        self.assertTrue(pt.verify_cylinder([0,100,7],2,c))
        self.assertFalse(pt.verify_cylinder([0,101,7],2,c))
        test={"prefix":[1,-2],"amplitude":3,"ratio":"-1/2"}
        w=pt.weakstar_modulus(2,test,"1/100",3)
        self.assertTrue(pt.verify_weakstar(2,test,"1/100",3,w))
        for n in range(w["index"],w["index"]+30):
            i=n+3
            self.assertLess(2*abs(3*Fraction(-1,2)**(i-2)),Fraction(1,100))
        self.assertFalse(pt.verify_weakstar(3,test,"1/100",3,w))
        w["index"]-=1
        self.assertFalse(pt.verify_weakstar(2,test,"1/100",3,w))
        zero=pt.weakstar_modulus(0,test,"1/100")
        self.assertEqual(zero["index"],0)

    def test_unbounded_is_not_weakstar(self):
        for n in (0,1,100,1000):
            c=pt.unbounded_counterexample(n)
            self.assertEqual(unpack(c["spike_amplitude"])*unpack(c["test_coordinate"]),1)
        self.assertEqual(pt.cylinder_modulus([1,2])["index"],3)

    def test_bad_inputs(self):
        for radius,eps in ((-1,1),(1,0),(True,1),(1,0.5)):
            with self.assertRaises(ValueError):
                pt.cube_net(radius,eps)
        for i in (True,-1,1.5):
            with self.assertRaises(ValueError):
                pt.cylinder_modulus([i])
        with self.assertRaises(ValueError):
            pt.weakstar_modulus(1,{"prefix":[],"amplitude":1,"ratio":1},1)
        c=pt.cube_net(1,"1/8")
        self.assertFalse(pt.verify_net(1,"1/8",dict(c,dimension=True)))


class SimplicialTransportTests(unittest.TestCase):
    def test_circle_orientation_and_collapse(self):
        for images,sign in (([0,1,2],1),([1,0,2],-1),([0,0,0],0)):
            c=st.transport(CIRCLE,CIRCLE,images)
            self.assertTrue(st.verify_transport(CIRCLE,CIRCLE,images,c))
            self.assertEqual(unpack(c["degrees"][1]["induced"]["entries"][0][0]),sign)
            bad=copy.deepcopy(c)
            bad["degrees"][1]["induced"]["entries"][0][0]=["2","1"]
            self.assertFalse(st.verify_transport(CIRCLE,CIRCLE,images,bad))
        with self.assertRaises(ValueError):
            st.transport(DISK,CIRCLE,[0,1,2])

    def test_different_dimensions_and_empty(self):
        c=st.transport(CIRCLE,DISK,[0,1,2])
        self.assertTrue(st.verify_transport(CIRCLE,DISK,[0,1,2],c))
        self.assertEqual(c["degrees"][1]["induced"]["cols"],0)
        c=st.transport([],CIRCLE,[])
        self.assertTrue(st.verify_transport([],CIRCLE,[],c))
        self.assertEqual(c["degrees"][0]["induced"]["rows"],0)

    def test_prism_exhaustive_on_triangle(self):
        maps=list(map(list,itertools.product(range(3),repeat=3)))
        for f in maps:
            for g in maps:
                c=st.contiguity(DISK,DISK,f,g)
                self.assertTrue(st.verify_contiguity(DISK,DISK,f,g,c))
        with self.assertRaises(ValueError):
            st.contiguity(CIRCLE,CIRCLE,[0,1,2],[1,2,0])

    def test_equivalence_and_forged_endpoints(self):
        edge=[[4,8]]
        point=[[9]]
        c=st.equivalence(edge,point,[9,9],[4],[[4,4],[4,8]],[[9]])
        self.assertTrue(st.verify_equivalence(edge,point,[9,9],[4],[[4,4],[4,8]],[[9]],c))
        self.assertFalse(st.verify_equivalence(edge,point,[9,9],[4],[[4,8]],[[9]],c))
        with self.assertRaises(ValueError):
            st.equivalence(CIRCLE,point,[9,9,9],[0],[[0,0,0],[0,1,2]],[[9]])

    def test_contravariant_composition(self):
        c=st.composition(CIRCLE,CIRCLE,CIRCLE,[1,0,2],[1,0,2])
        self.assertTrue(st.verify_composition(CIRCLE,CIRCLE,CIRCLE,[1,0,2],[1,0,2],c))
        self.assertEqual(unpack(c["degree_products"][1]["entries"][0][0]),1)
        # The middle complex can have a strictly higher dimension.
        c=st.composition(CIRCLE,DISK,[[7]],[0,1,2],[7,7,7])
        self.assertTrue(st.verify_composition(CIRCLE,DISK,[[7]],[0,1,2],[7,7,7],c))
        self.assertEqual(len(c["degree_products"]),3)
        c["degree_products"][0]["entries"][0][0]=["0","1"]
        self.assertFalse(st.verify_composition(CIRCLE,DISK,[[7]],[0,1,2],[7,7,7],c))

    def test_tga_overlay_remains_open(self):
        from mathos.research import topological_gaps
        r=topological_gaps.infrastructure_report()
        self.assertEqual(r["canonical_claim_promotions"],0)
        self.assertEqual(r["mathematical_certification"],"NOT_CERTIFIED")
        self.assertEqual(r["joint"]["status"],"BLOCKED")
        self.assertEqual(r["scoped_topology_transport"]["homotopy_and_cohomology"],
                         "mathos.research.simplicial_transport")

    def test_forged_prism_and_input(self):
        c=st.contiguity(DISK,DISK,[0,1,2],[0,0,0])
        bad=copy.deepcopy(c)
        bad["cochain_prism"][0]["entries"][1][0]=["20","1"]
        self.assertFalse(st.verify_contiguity(DISK,DISK,[0,1,2],[0,0,0],bad))
        for f in ([True,1,2],[0,1],[0,1,3]):
            with self.assertRaises(ValueError):
                st.transport(DISK,DISK,f)


if __name__=="__main__":
    unittest.main()
