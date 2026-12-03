import copy
import unittest
from tools import tga_concrete_kernel as k
from tools import tga_refutation_bridge as r


class ConcreteKernelTests(unittest.TestCase):
    def test_exact_branch_order(self):
        cnf=[(1,2),(1,-2),(-1,2),(-1,-2)]
        cert,_=r.search.produce(cnf,2)
        packet=r.checked(cnf,2,cert)["refutation"]
        source=k.translate(cnf,2,packet)
        self.assertIn("Refutation.split (x := (0 : Fin 2))",source)
        self.assertIn("root_refutation_unsat cnf node0",source)
        self.assertNotIn("native_decide",source)
        self.assertNotIn("sorry",source)
        self.assertEqual(source.count("private theorem node"),len(packet["steps"]))
        bad=copy.deepcopy(packet)
        bad["steps"].pop()
        with self.assertRaisesRegex(ValueError,"incomplete"):
            k.translate(cnf,2,bad)

    def test_false_local_premise_left_to_kernel(self):
        cnf=[[1]]
        packet={"schema":"remetheon.tga.explicit-refutation/1",
                "cnf_sha256":k.c.digest(cnf),"n":1,"steps":[["conflict",0]]}
        self.assertIn("(by decide) (by decide)",k.translate(cnf,1,packet))
        packet["cnf_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"binding"):
            k.translate(cnf,1,packet)

    def test_empty_clause_zero_variables(self):
        cnf=[[]]
        cert,_=r.search.produce(cnf,0)
        packet=r.checked(cnf,0,cert)["refutation"]
        self.assertIn("def cnf : List (Clause 0) := [[]]",k.translate(cnf,0,packet))


if __name__=="__main__":
    unittest.main()
