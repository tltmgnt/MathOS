import unittest
from fractions import Fraction
from remetheon.workspace_practice import practice, exercise, SKILLS


class PracticeTests(unittest.TestCase):
    def request(self, action, skill, index, **extra):
        return practice({"action":action,"skill":skill,"index":index,**extra})

    def test_all_300_exercises_native_grade(self):
        for skill in SKILLS:
            seen=set()
            for index in range(60):
                row=self.request("exercise",skill,index)
                self.assertNotIn(row["problem"],seen)
                seen.add(row["problem"])
                self.assertNotIn("answer",row)
                a,b,c=exercise(skill,index)
                answer=str(Fraction(c-b,a)) if a else ("Infinitely many solutions" if b==c else "No solution")
                self.assertTrue(self.request("grade",skill,index,answer=answer)["correct"])

    def test_fraction_and_degenerate_difficulty(self):
        for index in range(60):
            a,b,c=exercise("fraction",index)
            self.assertNotEqual(Fraction(c-b,a).denominator,1)
            a,b,c=exercise("classify",index)
            self.assertEqual(a,0)
            self.assertEqual(b==c,index%2==0)

    def test_possible_error_patterns(self):
        a,b,c=exercise("signed",0)
        self.assertEqual(self.request("grade","signed",0,answer=str(Fraction(c+b,a)))["pattern"],"possible-sign-error")
        a,b,c=exercise("divide",0)
        self.assertEqual(self.request("grade","divide",0,answer=str(c))["pattern"],"possible-missed-division")
        self.assertEqual(self.request("grade","classify",0,answer="No solution")["pattern"],"constant-comparison")

    def test_hint_does_not_return_solution(self):
        for skill in SKILLS:
            row=self.request("hint",skill,0)
            self.assertNotIn("answer",row)
            self.assertIn("message",row)

    def test_invalid_request_bounds(self):
        for skill,index in (("unknown",0),("divide",-1),("divide",60),("divide",True)):
            with self.assertRaises(ValueError):
                self.request("exercise",skill,index)
        for answer in ("1/0","NaN","0.2",""):
            with self.assertRaises(ValueError):
                self.request("grade","fraction",0,answer=answer)
        with self.assertRaises(ValueError):
            self.request("exercise","divide",0,answer="2")


if __name__ == "__main__":
    unittest.main()
