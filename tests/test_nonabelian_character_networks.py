import unittest
from fractions import Fraction as Q
from mathos.research import su2_haar_network as hn
from mathos.research import su2_cubical_measure as cm
from mathos.research import su2_strip_transfer as st
from mathos.research.analytic_intervals import unpack


class HaarTests(unittest.TestCase):
    def test_sphere_moments(self):
        self.assertEqual(hn.moment([2,0,0,0]),Q(1,4))
        self.assertEqual(hn.moment([4,0,0,0]),Q(1,8))
        self.assertEqual(hn.moment([2,2,0,0]),Q(1,24))
        self.assertEqual(hn.moment([1,1,0,0]),0)
        with self.assertRaises(ValueError):
            hn.moment([2,-1,0,0])

    def test_loop_and_orientation(self):
        shape=[1,1]
        w=hn.plaquette_words(shape)[0]
        rev=[-e for e in reversed(w)]
        self.assertEqual(unpack(hn.network(shape,[w])["haar_integral"]),0)
        c=hn.network(shape,[w,rev])
        self.assertEqual(unpack(c["haar_integral"]),1)
        self.assertTrue(hn.verify_network(shape,[w,rev],c))
        self.assertFalse(hn.verify_network(shape,[w,rev],dict(c,haar_integral=["2","1"])))
        self.assertEqual(unpack(hn.network(shape,[w]*4)["haar_integral"]),2)
        with self.assertRaises(ValueError):
            hn.network(shape,[[w[0]]])

    def test_closed_cube_network(self):
        shape=[1,1,1]
        w=hn.plaquette_words(shape)
        self.assertEqual(unpack(hn.network(shape,w)["haar_integral"]),Q(1,16))


class MeasureTests(unittest.TestCase):
    def test_cube_generated_interaction(self):
        c=cm.cube_correlation("1/4")
        self.assertTrue(c["independent_plaquette_model_excluded"])
        self.assertGreater(unpack(c["connected_correlation"]),0)
        self.assertEqual(unpack(c["partition"]),1+Q(1,4)**6/16)
        self.assertTrue(cm.verify_correlation("1/4",c))

    def test_4d_partition_and_tail(self):
        c=cm.measure([1,1,1,1],"1/8",[],6)
        a=c["partition_expansion"]
        self.assertEqual(a["parity_admissible_counts"][6],8)
        self.assertEqual(unpack(a["integrated_coefficients_through_cutoff"][6]),Q(1,2))
        self.assertGreater(unpack(a["absolute_tail_upper"]),0)
        self.assertFalse(c["exact_partition"])
        lo,hi=map(unpack,c["partition_interval"])
        self.assertLessEqual(lo,hi)
        with self.assertRaises(ValueError):
            cm.measure([1,1,1,1],"1/2",[],6)

    def test_planar_coarse_rectangle(self):
        c=cm.rectangle([2,1],"1/4",1,2)
        self.assertEqual(list(map(unpack,c["trace_moments"][0]["interval"])),[Q(1,32)]*2)
        self.assertEqual(list(map(unpack,c["trace_moments"][1]["interval"])),[Q(1)]*2)
        self.assertTrue(cm.verify_rectangle([2,1],"1/4",1,2,c))
        self.assertFalse(c["full_effective_action_reconstructed"])

    def test_4d_coarse_rectangle(self):
        c=cm.rectangle([2,1,1,1],"1/16",1,2)
        self.assertEqual(unpack(c["trace_moments"][0]["numerator"]["integrated_coefficients_through_cutoff"][2]),Q(1,2))
        self.assertGreater(unpack(c["trace_moments"][0]["numerator"]["absolute_tail_upper"]),0)
        self.assertFalse(cm.verify_rectangle([2,1,1,1],"1/16",1,2,dict(c,full_effective_action_reconstructed=True)))


class TransferTests(unittest.TestCase):
    def test_recoupled_transfer(self):
        c=st.transfer("1/4","1/12","1/4")
        self.assertEqual(list(map(unpack,c["temporal_eigenvalues"])),
                         [1,Q(1,8)**4,Q(1,8)**4,Q(1,8)**6,Q(1,8)**6/36])
        self.assertEqual(unpack(c["basis_gram"]["entries"][4][4]),Q(3,4))
        self.assertTrue(c["full_strip_gap_strict"])
        self.assertTrue(st.verify_transfer("1/4","1/12","1/4",c))
        self.assertFalse(st.verify_transfer("1/4","1/12","1/4",dict(c,compressed_span_invariant_under_spatial_weight=True)))
        self.assertEqual(list(map(unpack,st.transfer(0,0,0)["temporal_eigenvalues"])),[1,0,0,0,0])
        with self.assertRaises(ValueError):
            st.transfer("1/2",0,0)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_nonabelian_character_networks"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
