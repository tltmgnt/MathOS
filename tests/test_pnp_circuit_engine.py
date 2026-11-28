import itertools
import json
import random
import unittest

from mathos.research.pnp_circuit_engine import (
    circuit,evaluate,compare,verify_comparison,metrics,algebraic_certificate,
    verify_algebraic,fold_family,compare_algebraic,verify_algebraic_comparison,
    gate_clauses,
)


class CircuitTests(unittest.TestCase):
    def test_gate_truth_tables(self):
        for op,arity in (("false",0),("true",0),("not",1),("and",2),("or",2),("xor",2)):
            args=list(range(1,arity+1))
            c=circuit(arity,[{"op":op,"args":args}],arity+1)
            clauses=gate_clauses(op,args,arity+1)
            for a in itertools.product((False,True),repeat=arity):
                for z in (False,True):
                    vals=(False,*a,z)
                    sat=all(any(vals[abs(x)]==(x>0) for x in row) for row in clauses)
                    self.assertEqual(sat,z==evaluate(c,a))

    def test_random_independent_truth_table_oracle(self):
        rng=random.Random(817)
        def gen():
            gates=[]
            for i in range(8):
                op,arity=rng.choice([("and",2),("or",2),("xor",2),("not",1),("true",0)])
                gates.append({"op":op,"args":[rng.randint(1,4+i) for _ in range(arity)]})
            return circuit(4,gates,rng.randint(1,12))
        for _ in range(80):
            a,b=gen(),gen()
            expected=all(evaluate(a,v)==evaluate(b,v) for v in itertools.product((False,True),repeat=4))
            r=compare(a,b)
            self.assertTrue(verify_comparison(a,b,json.loads(json.dumps(r))))
            self.assertEqual(r["status"]=="equivalent",expected)
            algebra=compare_algebraic(a,b)
            self.assertTrue(verify_algebraic_comparison(a,b,algebra))
            self.assertEqual(algebra["status"]=="equivalent",expected)

    def test_unbounded_family_certificates(self):
        a,b=fold_family(257,"and"),fold_family(257,"and",balanced=False)
        cert=algebraic_certificate(a)
        self.assertTrue(verify_algebraic(a,cert))
        self.assertEqual(cert["bounds"],{"degree":257,"essential_inputs":257,
                                         "depth_lower_bound":9,"binary_gate_lower_bound":256})
        self.assertEqual(metrics(a)["depth"],9)
        self.assertEqual(metrics(b)["depth"],256)
        result=compare_algebraic(a,b)
        self.assertEqual(result["status"],"equivalent")
        self.assertTrue(verify_algebraic_comparison(a,b,result))
        # Parity has linear ANF even for differently structured circuits.
        a,b=fold_family(128,"xor"),fold_family(128,"xor",balanced=False)
        result=compare_algebraic(a,b)
        self.assertEqual(result["status"],"equivalent")
        self.assertTrue(verify_algebraic_comparison(a,b,result))

    def test_tamper_and_invalid_solver(self):
        a=fold_family(12,"and")
        b=fold_family(12,"xor")
        cert=algebraic_certificate(a)
        cert["bounds"]["degree"]=13
        self.assertFalse(verify_algebraic(a,cert))
        cert=algebraic_certificate(a)
        cert["trace"][-1]=[]
        self.assertFalse(verify_algebraic(a,cert))
        r=compare(a,b)
        self.assertEqual(r["status"],"different")
        r["status"]="equivalent"
        self.assertFalse(verify_comparison(a,b,r))
        with self.assertRaises(ValueError):
            compare(a,b,solver=lambda n,c: {"status":"unsat","rup":[[]]})
        with self.assertRaises(ValueError):
            circuit(1,[{"op":"not","args":[2]}],2)

    def test_dead_gates_and_cancellation(self):
        c=circuit(2,[{"op":"xor","args":[1,1]},{"op":"and","args":[1,2]}],3)
        self.assertEqual(metrics(c),{"gates":1,"depth":1,"reachable_inputs":1})
        self.assertEqual(algebraic_certificate(c)["bounds"]["essential_inputs"],0)
        zero=circuit(2,[{"op":"false","args":[]}],3)
        self.assertEqual(compare(c,zero)["status"],"equivalent")
        self.assertEqual(compare_algebraic(c,zero)["status"],"equivalent")

    def test_structural_sharing(self):
        a=fold_family(300,"xor")
        self.assertEqual(compare(a,a)["status"],"equivalent")


if __name__=="__main__":
    unittest.main()
