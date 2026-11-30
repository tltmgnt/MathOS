import unittest
from fractions import Fraction as Q
from mathos.research.analytic_intervals import unpack
from mathos.research import su2_intertwiner_projector as ip
from mathos.research import su2_representation_surface as s
from mathos.research import su2_representation_transfer as t


class IntertwinerTests(unittest.TestCase):
    def test_fusion(self):
        self.assertEqual(ip.fusion(2,3),[1,3,5])
        self.assertEqual(ip.multiplicities([1,1,1,1]),{0:2,2:3,4:1})
        self.assertEqual(ip.multiplicities([1,2]).get(0,0),0)

    def test_fundamental_projector(self):
        c=ip.projector([1,1])
        self.assertEqual(c["invariant_rank"],1)
        P=[list(map(unpack,row)) for row in c["projector_zero_weight_block"]]
        self.assertEqual(P,[[Q(1,2),Q(-1,2)],[Q(-1,2),Q(1,2)]])
        self.assertTrue(ip.verify_projector([1,1],c))
        self.assertFalse(ip.verify_projector([1,1],dict(c,invariant_rank=2)))

    def test_adjoint_projector(self):
        c=ip.projector([2,2])
        self.assertEqual(c["invariant_rank"],1)
        self.assertEqual(list(map(unpack,c["gram_diagonal"])),[1,Q(1,4),1])
        self.assertEqual(ip.projector([2,2,2])["invariant_rank"],1)
        self.assertEqual(ip.projector([1,1,1,1])["invariant_rank"],2)

    def test_selection(self):
        self.assertFalse(s.link_selection([1,1,1])["center_parity_even"])
        c=s.link_selection([2,4])
        self.assertTrue(c["center_parity_even"])
        self.assertFalse(c["invariant_possible"])
        self.assertTrue(s.link_selection([2,2,2])["invariant_possible"])

    def test_character_product(self):
        c=ip.character_product(1,1,2)
        self.assertEqual([[n,unpack(v)] for n,v in c["channels"]],[[0,Q(1,4)],[2,Q(3,4)]])
        self.assertEqual(unpack(c["weighted_norm"]),Q(13,4))

    def test_validation(self):
        with self.assertRaises(ValueError):
            ip.projector([2]*6)
        with self.assertRaises(ValueError):
            ip.fusion(-1,2)


class SurfaceTests(unittest.TestCase):
    def test_marked_tails(self):
        modes=[(1,"1/100000"),(2,"1/200000")]
        a=s.criterion(4,modes,2,2,4,4)
        b=s.criterion(4,modes,2,2,8,8)
        self.assertTrue(a["kp"]["kp_condition_holds"])
        self.assertEqual(unpack(a["weighted_single_plaquette_norm"]),Q(1,25000))
        for key in ("pressure_size_tail_upper","pressure_total_label_tail_upper","joint_omitted_pressure_upper"):
            self.assertEqual(unpack(a[key]),16*unpack(b[key]))
        self.assertTrue(s.verify_criterion(4,modes,2,2,4,4,a))

    def test_character_orthogonality(self):
        from mathos.research.su2_haar_network import plaquette_words
        shape=[1,1]
        word=plaquette_words(shape)[0]
        for a,b in ((1,1),(2,2),(1,2),(2,4)):
            c=s.network(shape,[(word,a),(word,b)])
            self.assertEqual(unpack(c["unnormalized_haar_integral"]),int(a==b))
        c=s.network(shape,[(word,2)]*3)
        self.assertEqual(unpack(c["unnormalized_haar_integral"]),1)
        self.assertTrue(s.verify_network(shape,[(word,2)]*3,c))

    def test_cube_network(self):
        from mathos.research.su2_haar_network import plaquette_words
        shape=[1,1,1]
        words=plaquette_words(shape)
        c=s.network(shape,[(w,1) for w in words])
        self.assertEqual(unpack(c["unnormalized_haar_integral"]),Q(1,16))

    def test_failed_kp(self):
        c=s.criterion(4,[(1,"1/10")])
        self.assertFalse(c["kp"]["kp_condition_holds"])
        self.assertIsNone(c["joint_omitted_pressure_upper"])


class TransferTests(unittest.TestCase):
    edges=[(0,1),(1,2),(2,3),(0,3)]
    modes=[(1,"1/2"),(2,"1/4")]

    def test_exact_cycle(self):
        c=t.transfer(4,self.edges,self.modes)
        self.assertEqual(c["graph_girth"],4)
        self.assertEqual(unpack(c["max_nontrivial_temporal_multiplier"]),Q(1,8))
        self.assertEqual(unpack(c["excited_ratio_upper"]),Q(1,4096))
        self.assertTrue(c["temporal_only_ratio_exact"])
        self.assertTrue(c["positive_transfer"])
        self.assertTrue(t.verify_transfer(4,self.edges,self.modes,[],1,c))

    def test_spatial_weight(self):
        loops=[([0,1,2,3,0],[(1,"1/4")])]
        c=t.transfer(4,self.edges,self.modes,loops)
        self.assertEqual(list(map(unpack,c["spatial_weight_bounds"])),[Q(3,4),Q(5,4)])
        self.assertEqual(unpack(c["excited_ratio_upper"]),Q(5,12288))
        self.assertFalse(c["temporal_only_ratio_exact"])
        self.assertTrue(c["strict_ratio_certified"])

    def test_forest(self):
        c=t.transfer(3,[(0,1),(1,2)],self.modes)
        self.assertTrue(c["physical_space_constants_only"])
        self.assertIsNone(c["graph_girth"])
        self.assertEqual(unpack(c["excited_ratio_upper"]),0)

    def test_reflection_positivity_reject(self):
        with self.assertRaises(ValueError):
            t.transfer(4,self.edges,[(1,"-1/4")])
        with self.assertRaises(ValueError):
            t.transfer(4,self.edges,self.modes,[([0,1,3,0],[(1,"1/4")])])

    def test_scaling(self):
        c=t.scaling_diagnostic([1,"1/2","1/4"],["1/4","1/2","9/10"],1)
        self.assertEqual([s["target_gap_certified"] for s in c["stages"]],[True,True,False])
        self.assertFalse(c["all_supplied_scales_certified"])
        self.assertFalse(c["physical_continuum_limit_certified"])

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_spin_foam_transfer_rg"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
