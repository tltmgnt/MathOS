import copy
import json
import random
import unittest
from mathos.research.pnp_characteristic import certify,verify,signed_relation
from mathos.research.pnp_characteristic_frontier import run,audit
from mathos.research.pnp_growing_width import family
from mathos.research.pnp_inference_complexity import budget


class TestCharacteristic(unittest.TestCase):
    def test_signed_relation(self):
        s=5
        n,f,rows=family(s)
        a=sum(1<<(v-1) for v in rows[0][0])
        c=sum(1<<(v-1) for v in rows[1][0])
        self.assertEqual(signed_relation(s,rows,0,a,4,budget()),{"support":[0],"sign":-1})
        self.assertEqual(signed_relation(s,rows,a,c,4,budget()),{"support":[0,1],"sign":-1})
        self.assertEqual(signed_relation(s,rows,0,c,4,budget()),{"support":[1],"sign":1})
        self.assertIsNone(signed_relation(s,rows,0,1,4,budget()))
        # Multiplication by the same character preserves the signed
        # relation whenever both input and output degrees are eligible.
        for v in range(n):
            x,y=a^(1<<v),c^(1<<v)
            if x.bit_count()<=4 and y.bit_count()<=4:
                self.assertEqual(signed_relation(s,rows,x,y,4,budget()),
                                 signed_relation(s,rows,a,c,4,budget()))

    def test_sign_composition(self):
        rng=random.Random(33033)
        s=6
        n,f,rows=family(s)
        masks=[sum(1<<(v-1) for v in vs) for vs,_ in rows]
        for _ in range(60):
            i,j,k=rng.sample(range(len(rows)),3)
            a,b,c=(masks[x] for x in (i,j,k))
            ab=signed_relation(s,rows,a,b,5,budget())
            bc=signed_relation(s,rows,b,c,5,budget())
            ac=signed_relation(s,rows,a,c,5,budget())
            self.assertEqual(ab["sign"]*bc["sign"],ac["sign"])
            self.assertEqual(set(ab["support"])^set(bc["support"]),set(ac["support"]))

    def test_tamper(self):
        n,f,_=family(5)
        r=certify(5,n,f,budget())
        self.assertTrue(verify(5,n,f,json.loads(json.dumps(r)),budget()))
        for key,value in (("degree",5),("field",2),("binary_sum",[]),
                          ("odd_field_refutation_degree_lower",6),("input_sha256","bad"),
                          ("local_coefficient_pairs",0)):
            with self.assertRaises(ValueError):
                verify(5,n,f,{**r,key:value},budget())
        q=copy.deepcopy(r)
        q["torus"]["rows"]=list(q["torus"]["rows"])
        vs,rhs=q["torus"]["rows"][0]
        q["torus"]["rows"][0]=(vs,1-rhs)
        with self.assertRaises(ValueError):
            verify(5,n,f,q,budget())

    def test_pipeline(self):
        r=run()
        self.assertEqual(r["completion"],"completed",r.get("reason"))
        self.assertTrue(audit(json.loads(json.dumps(r))))
        self.assertEqual(r["summary"]["cases"],20)
        self.assertEqual(r["summary"]["odd_separations"],10)
        self.assertEqual(r["summary"]["max_variables"],512)
        self.assertEqual(r["summary"]["max_odd_field_degree_lower"],16)
        with self.assertRaises(ValueError):
            audit({**r,"rows":r["rows"][:-1]})
        with self.assertRaises(ValueError):
            audit({**r,"p_not_equals_np_established":True})


if __name__=="__main__":
    unittest.main()
