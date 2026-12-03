import unittest
from fractions import Fraction
from unittest.mock import patch

from remetheon.workspace_tutor import tutor


class TutorTests(unittest.TestCase):
    def call(self, action, problem="2x + 5 = 13", **extra):
        return tutor({"problem": problem, "action": action, **extra})

    def test_progressive_hints_do_not_return_answer_or_derivation(self):
        rows = [self.call("hint", level=n) for n in range(1, 4)]
        self.assertEqual([r["level"] for r in rows], [1, 2, 3])
        self.assertEqual(len({r["message"] for r in rows}), 3)
        for row in rows:
            self.assertNotIn("answer", row)
            self.assertNotIn("steps", row)
            self.assertNotIn("verification_status", row)

    def test_exact_rational_derivations_agree(self):
        for a,b,c in ((2,5,13),(3,0,1),(-3,4,2),(1,-5,-7)):
            problem=f"{a}x + {b} = {c}" if b>=0 else f"{a}x - {-b} = {c}"
            one=self.call("derive", problem)
            two=self.call("alternative", problem)
            self.assertEqual(Fraction(one["answer"]),Fraction(c-b,a))
            self.assertEqual(one["answer"],two["answer"])
            self.assertEqual(one["verification_status"],"verified")
            self.assertEqual(one["evidence"]["left"],one["evidence"]["right"])
            self.assertTrue(two["evidence"]["equal"])
            self.assertNotEqual(one["steps"][1],two["steps"][1])

    def test_degenerate_cases_never_divide_by_zero(self):
        for problem,answer in (("0x=0","Infinitely many solutions"),("0x=1","No solution")):
            for action in ("derive","alternative"):
                result=self.call(action,problem)
                self.assertEqual(result["answer"],answer)
                self.assertEqual(result["evidence"]["kind"],"constant-classification")
            self.assertTrue(self.call("check-answer",problem,answer=answer)["correct"])
            self.assertIn("undefined",self.call("why",problem,topic="divide")["message"])

    def test_answer_check_accepts_equivalent_exact_fractions(self):
        self.assertTrue(self.call("check-answer","3x=1",answer="2/6")["correct"])
        result=self.call("check-answer","3x=1",answer="1/2")
        self.assertFalse(result["correct"])
        self.assertNotIn("answer",result)
        for bad in ("1/0","NaN","0.333","1/2/3","x"*65):
            with self.assertRaises(ValueError):
                self.call("check-answer","3x=1",answer=bad)

    def test_contextual_followups_and_request_limits(self):
        self.assertIn("5",self.call("why",topic="subtract")["message"])
        self.assertIn("2",self.call("why",topic="divide")["message"])
        for problem in ("x^2=4","x=1/3","*x=2","x"*513,"1000000000001x=2"):
            with self.assertRaises(ValueError):
                self.call("derive",problem)
        for level in (0,4,True,"1"):
            with self.assertRaises(ValueError):
                self.call("hint",level=level)
        with self.assertRaises(ValueError):
            self.call("why",topic="unknown")
        with self.assertRaises(ValueError):
            self.call("derive",unexpected=True)

    def test_native_disagreement_fails_closed(self):
        with patch("remetheon.workspace_tutor.MathEngine.solve_linear",return_value={"answer":"9","verification_status":"verified"}):
            with self.assertRaises(RuntimeError):
                self.call("derive")


if __name__ == "__main__":
    unittest.main()
