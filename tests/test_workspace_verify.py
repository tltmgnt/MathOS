import unittest
from remetheon.workspace_verify import verify, equation, Unsupported


def check(problem, *steps):
    return verify({"problem":problem,"steps":list(steps)})


def step(rule, equation, operand=None):
    return {"rule":rule,"equation":equation,**({"operand":operand} if operand is not None else {})}


class ProofTests(unittest.TestCase):
    def test_complete_standard_and_alternative(self):
        for chain in (
            [step("subtract","2x=8","5"),step("divide","x=4","2")],
            [step("divide","x+5/2=13/2","2"),step("subtract","x=4","5/2")],
        ):
            r=check("2x+5=13",*chain)
            self.assertEqual(r["status"],"verified-complete")
            self.assertEqual(r["solution_set"],{"kind":"unique","value":"4"})
            self.assertTrue(all(s["evidence"]["solution_set_preserved"] for s in r["steps"]))

    def test_first_error_blocks_later_even_if_answer_correct(self):
        r=check("2x+5=13",step("subtract","2x=9","5"),step("divide","x=4","2"))
        self.assertEqual(r["first_unverified_step"],1)
        self.assertEqual([s["status"] for s in r["steps"]],["invalid","blocked"])
        self.assertNotIn("solution_set",r)

    def test_same_solution_is_not_declared_operation(self):
        r=check("2x=8",step("simplify","x=4"))
        self.assertEqual(r["status"],"invalid")

    def test_zero_operations_rejected(self):
        for rule in ("multiply","divide"):
            self.assertEqual(check("2x=8",step(rule,"0=0","0"))["status"],"invalid")
        self.assertEqual(check("2x=8",step("divide","x=4","1/0"))["status"],"invalid")
        self.assertEqual(check("2x=8",step("simplify","2x=8/0"))["status"],"invalid")

    def test_exact_fraction_swap_and_expansion(self):
        r=check("1=3(x+1)-3",step("simplify","1=3x"),step("swap","3x=1"),step("divide","x=1/3","3"))
        self.assertEqual(r["solution_set"]["value"],"1/3")
        self.assertEqual(r["steps"][-1]["evidence"]["actual"][1]["constant"],"1/3")

    def test_degenerate_classification(self):
        for p,kind in (("0x=0","all"),("0x=1","none")):
            self.assertEqual(check(p,step("classify",kind))["solution_set"],{"kind":kind})
        self.assertEqual(check("0x=1",step("classify","all"))["status"],"invalid")

    def test_incomplete_is_not_complete(self):
        r=check("2x+5=13",step("subtract","2x=8","5"))
        self.assertEqual(r["status"],"verified-incomplete")
        self.assertNotIn("solution_set",r)

    def test_unsupported_grammar_and_bounds(self):
        for p in ("x^2=4","x*x=4","1/x=2","2 3x=1","x=1=2","(" * 21 + "x" + ")" * 21 + "=1","9"*26+"x=1"):
            with self.subTest(p=p),self.assertRaises(Unsupported):
                equation(p)
        self.assertEqual(check("x=1",step("simplify","x^2=1"))["status"],"unsupported")
        with self.assertRaises(ValueError):
            check("x=1",*[step("simplify","x=1")]*13)


if __name__ == "__main__":
    unittest.main()
