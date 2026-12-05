import itertools
import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_criterion_synthesis as c
from mathos.research import navier_stokes_strategy as strategy


def shear(a,k=1):
    return [{"k":[i,0,0],"j":0,"u":[[0,0],[a,0],[0,0]]}
            for i in (-k,k)]


class SynthesisTests(unittest.TestCase):
    def test_exact_counterexample(self):
        for C in (0,Q(1,2),1,Q(4,3),Q(1366,1000)):
            w=c.symbol_constant(C)
            self.assertEqual(w["status"],"refuted_symbol_bound")
            k=w["counterexample"]["frequency"]
            i=w["counterexample"]["column"]
            basis=tuple((Q(j==i),Q(0)) for j in range(3))
            actual=sum(abs(x)+abs(y) for x,y in ns._project(k,basis))
            self.assertEqual(actual,unpack(w["counterexample"]["column_norm"]))
            self.assertGreater(actual,C)
            self.assertTrue(c.verify_symbol(C,json.loads(json.dumps(w))))
        w=c.symbol_constant(Q(4,3))
        self.assertEqual(w["counterexample"]["frequency"],[3,4,4])
        self.assertEqual(unpack(w["counterexample"]["column_norm"]),Q(56,41))
        w["counterexample"]["frequency"]=[0,0,0]
        self.assertFalse(c.verify_symbol(Q(4,3),w))

    def test_universal_sos_and_diffusion(self):
        C=Q(11,8)
        w=c.symbol_constant(C)
        self.assertEqual(w["status"],"universal_symbol_bound")
        self.assertGreater(unpack(w["sos_margin"]),0)
        # Finite spot checks are independent of the algebraic proof.
        for k in [(1,-2,3),(10**80,10**80-1,-10**80),(0,1,0)]:
            for i in range(3):
                self.assertLessEqual(c._column(k,i),C)
        d=c.diffusion_constant(Q(1,3))
        self.assertEqual(d["status"],"universal_diffusion_bound")
        self.assertTrue(c.verify_diffusion(Q(1,3),d))
        self.assertEqual(c.diffusion_constant(Q(1,2))["counterexample"]["frequency"],[1,1,1])

    def test_lazy_refinement(self):
        brackets=list(itertools.islice(c.refine(),301))
        for j,b in enumerate(brackets):
            lo,hi=(unpack(b[k]["constant"]) for k in ("lower","upper"))
            self.assertEqual(unpack(b["width"]),Q(1,2**(j+1)))
            self.assertEqual(b["lower"]["status"],"refuted_symbol_bound")
            self.assertEqual(b["upper"]["status"],"universal_symbol_bound")
            self.assertLess(2*lo*(lo-1),1)
            self.assertGreaterEqual(2*hi*(hi-1),1)

    def test_improved_criterion_and_scaling(self):
        u=shear("1/10")
        w=c.synthesize(u,1,[0,1000])
        self.assertEqual(w["status"],"sufficient_criterion_found")
        p=w["criterion"]
        self.assertEqual(unpack(p["initial_critical"]),Q(1,5))
        self.assertEqual(unpack(p["margin"]),Q(1,30))
        self.assertEqual(unpack(p["integrated_X1_bound"]),6)
        self.assertEqual(unpack(p["integrated_X0_squared_bound"]),Q(6,5))
        self.assertTrue(c.verify_synthesis(u,1,[0,1000],json.loads(json.dumps(w))))
        high=shear(Q(10**80,10),10**80)
        self.assertEqual(c.synthesize(high,1,[0])["criterion"]["margin"],p["margin"])
        p["margin"]=["0","1"]
        self.assertFalse(c.verify_synthesis(u,1,[0,1000],w))

    def test_strict_target_and_obstruction(self):
        u=shear(Q(50,411))
        w=c.synthesize(u,1)
        self.assertEqual(unpack(w["strict_constant_target"]),Q(137,100))
        self.assertGreater(len(w["trace"]),1)
        self.assertEqual(w["status"],"sufficient_criterion_found")
        self.assertLess(unpack(w["criterion"]["symbol"]["constant"]),Q(137,100))
        bad=c.synthesize(shear(1),1)
        self.assertEqual(bad["status"],"template_obstructed")
        self.assertIsNone(bad["criterion"])
        self.assertTrue(bad["obstruction"]["target_test"]["counterexample"])
        self.assertTrue(c.verify_synthesis(shear(1),1,None,bad))
        self.assertEqual(c.criterion(shear("1/10"),1,Q(4,3))["status"],"refuted_inequality_template")
        self.assertEqual(c.criterion(shear(Q(1,9)),1,Q(3,2))["status"],"inconclusive")
        self.assertEqual(c.synthesize([],1)["status"],"sufficient_criterion_found")

    def test_strategy_integration_and_validation(self):
        u=shear("1/10")
        w=strategy.assess(u,1,1,[])
        self.assertEqual(w["status"],"global_synthesized_critical")
        self.assertTrue(strategy.verify(u,1,1,[],w))
        with self.assertRaises(ValueError):
            c.symbol_constant(-1)
        with self.assertRaises(ValueError):
            c.synthesize([],0)
        with self.assertRaises(ValueError):
            c.synthesize([],1,[-1])
        with self.assertRaises(ValueError):
            c.synthesize([{"k":[0,0,0],"j":0,"u":[[1,0],[0,0],[0,0]]}],1)


if __name__=="__main__":
    unittest.main()
