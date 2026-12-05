import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_localized as l
from mathos.research import navier_stokes_ancient as a


def monomial(c,t=0,x=0,y=0,z=0):
    return {"powers":[t,x,y,z],"coefficient":c}


class LocalizedTests(unittest.TestCase):
    def test_exact_pressure_driven_solution(self):
        u=[[monomial(1,t=1)],[],[]]
        p=[monomial(-1,x=1)]
        w=l.localized(u,p,1,2,1)
        self.assertEqual(w["status"],"exact_local_solution")
        self.assertEqual(w["residual"],[[],[],[]])
        self.assertEqual(unpack(w["initial_energy"]),Q(1,2)*Q(32,15)**3)
        self.assertEqual(unpack(w["final_energy"]),0)
        self.assertEqual(unpack(w["pressure_velocity_flux"]),-unpack(w["initial_energy"]))
        self.assertTrue(l.verify_localized(u,p,1,2,1,json.loads(json.dumps(w))))
        w["pressure_velocity_flux"]=["0","1"]
        self.assertFalse(l.verify_localized(u,p,1,2,1,w))

    def test_residual_and_rational_zoom(self):
        u=[[monomial(2,t=1,y=2)],[],[]]
        p=[monomial(3,x=1,y=1)]
        center=["1/3","-1/2","2/3",4]
        d=Q(1,17)
        c=l.rescaling(u,p,"2/3","1/2","3/4",center,d)
        self.assertEqual(c["physical"]["status"],"approximation_balance")
        self.assertTrue(l.verify_rescaling(u,p,"2/3","1/2","3/4",center,d,c))
        self.assertEqual(unpack(c["rescaled"]["radius"]),Q(17,2))
        self.assertEqual(unpack(c["rescaled"]["dissipation"]),
                         17*unpack(c["physical"]["dissipation"]))
        c["rescaled"]["residual"]=[[],[],[]]
        self.assertFalse(l.verify_rescaling(u,p,"2/3","1/2","3/4",center,d,c))

    def test_ancient_affine_profile(self):
        u=[[monomial(1,x=1)],[monomial(-1,y=1)],[]]
        p=[monomial(-1,x=2)]
        c=a.certify(u,p,1,1)
        self.assertEqual(c["profile_status"],"exact_polynomial_profile")
        self.assertEqual(c["global_polynomial_L3"],"excluded")
        self.assertFalse(c["zero_extension_C2"])
        self.assertTrue(a.verify(u,p,1,1,json.loads(json.dumps(c))))
        self.assertEqual(unpack(c["residual_work"]),0)
        bad=a.certify(u,[],1,1)
        self.assertEqual(bad["profile_status"],"nonzero_residual")
        self.assertFalse(a.verify(u,[],1,1,c))
        zero=a.certify([[],[],[]],[],1,1)
        self.assertTrue(zero["zero_extension_C2"])
        self.assertEqual(zero["global_polynomial_L3"],"zero_velocity")

    def test_compact_face_traces_and_nonzero_residual(self):
        # Stream function product vanishes to fourth order on each face.
        psi=l.const(1)
        for j in range(1,4):
            x=l.variable(j)
            b=l.add(l.const(1),l.scale(l.mul(x,x),-1))
            psi=l.mul(psi,l.mul(l.mul(b,b),l.mul(b,b)))
        v=[l.derivative(psi,2),l.scale(l.derivative(psi,1),-1),{}]
        self.assertTrue(a._compact_c2(v,Q(1)))
        self.assertTrue(any(l._residual(v,{},Q(1),profile=True)))
        self.assertFalse(a._compact_c2(v,Q(2)))

    def test_high_degree_and_malformed(self):
        u=[[monomial(1,y=70)],[],[]]
        d=Q(1,10**40)
        c=l.rescaling(u,[],1,1,1,[0,0,0,0],d)
        self.assertTrue(l.verify_rescaling(u,[],1,1,1,[0,0,0,0],d,c))
        with self.assertRaises(ValueError):
            l.localized([[monomial(1,x=1)],[],[]],[],1,1,1)
        with self.assertRaises(ValueError):
            a.certify([[monomial(1,t=1)],[],[]],[],1,1)
        with self.assertRaises(ValueError):
            l.zoom([[],[],[]],[],[0,0,0,0],0)


if __name__=="__main__":
    unittest.main()
