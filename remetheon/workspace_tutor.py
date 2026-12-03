"""Bounded deterministic learner guidance; no model calls or learner storage."""
from fractions import Fraction
import re

from remetheon.math_engine import MathEngine

EQUATION = re.compile(r"([+-]?[0-9]+\s*\*?\s*|[+-]?\s*)x\s*([+-] *[0-9]+)?\s*=\s*([+-]?[0-9]+)", re.ASCII)
ANSWER = re.compile(r"[+-]?[0-9]+(?:/[+-]?[0-9]+)?", re.ASCII)
ACTIONS = ("hint", "derive", "alternative", "check-answer", "why")


def coefficients(problem):
    if type(problem) is not str or not 1 <= len(problem.strip()) <= 512:
        raise ValueError("Invalid equation")
    match = EQUATION.fullmatch(problem.strip())
    if not match:
        raise ValueError("Tutor supports integer-coefficient linear equations only")
    coeff, constant, right = (v.replace(" ", "").replace("\t", "").replace("\n", "").replace("\r", "").replace("\v", "").replace("\f", "") if v else "" for v in match.groups())
    coeff = coeff.rstrip("*")
    a = 1 if coeff in ("", "+") else -1 if coeff == "-" else int(coeff)
    b, c = int(constant or "0"), int(right)
    if any(abs(v) > 10**12 for v in (a, b, c)):
        raise ValueError("Tutor coefficients exceed guidance limits")
    # Use canonical syntax to agree with the native solver.
    return a, b, c


def signed_term(b):
    return f" + {b}" if b >= 0 else f" - {-b}"


def canonical_equation(a, b, c):
    return f"{a}x{signed_term(b)} = {c}"


def rational(raw):
    if type(raw) is not str or len(raw) > 64 or not ANSWER.fullmatch(raw.strip()):
        raise ValueError("Enter an integer or exact fraction")
    parts = raw.strip().split("/")
    n = int(parts[0])
    d = int(parts[1]) if len(parts) == 2 else 1
    if not d or abs(n) > 10**24 or abs(d) > 10**24:
        raise ValueError("Invalid or oversized fraction")
    return Fraction(n, d)


def tutor(payload):
    if type(payload) is not dict or not {"problem", "action"} <= set(payload):
        raise ValueError("Invalid tutor request")
    action = payload["action"]
    if action not in ACTIONS:
        raise ValueError("Unsupported tutor action")
    expected = {"problem", "action"} | ({"level"} if action == "hint" else
                {"answer"} if action == "check-answer" else {"topic"} if action == "why" else set())
    if set(payload) != expected:
        raise ValueError("Unexpected tutor request fields")
    a, b, c = coefficients(payload["problem"])
    base = {"action": action, "scope": "Supported linear equation; deterministic local guidance"}
    if action == "hint":
        level = payload["level"]
        if type(level) is not int or not 1 <= level <= 3:
            raise ValueError("Hint level must be 1, 2 or 3")
        if a == 0:
            hints = ["The coefficient of x is zero. Focus on the remaining constants.",
                     "Simplify the left side. Compare the constant on each side.",
                     "Equal constants mean every x works; unequal constants mean no x works."]
        else:
            hints = ["Identify the coefficient of x and the constant term. Isolate the x term.",
                     f"Subtract the constant ({b}) from both sides.",
                     f"Divide both sides of {a}x = {c-b} by the nonzero coefficient ({a})."]
        return {**base, "level": level, "message": hints[level-1]}
    if action == "why":
        topic = payload["topic"]
        if topic not in ("subtract", "divide", "verify", "zero"):
            raise ValueError("Unknown follow-up topic")
        messages = {
            "subtract": f"Subtracting {b} from both sides preserves equality and cancels the constant on the left.",
            "divide": (f"Dividing both sides by the nonzero coefficient {a} preserves equality and isolates x."
                       if a else "Dividing by zero is undefined. Compare the remaining constants instead."),
            "verify": "Substitute an exact rational candidate in the original equation. Equality confirms that candidate satisfies the equation.",
            "zero": ("With zero coefficient, the equation is independent of x. Compare the two constants."
                     if not a else "The coefficient is nonzero, so this equation has exactly one rational solution."),
        }
        return {**base, "message": messages[topic]}
    native = MathEngine().solve_linear(canonical_equation(a,b,c))
    answer = str(Fraction(c-b,a)) if a else ("Infinitely many solutions" if b == c else "No solution")
    if native.get("answer") != answer or native.get("verification_status") != "verified":
        raise RuntimeError("Native solver and tutor disagree")
    if action == "check-answer":
        raw = payload["answer"]
        if type(raw) is not str or not 1 <= len(raw.strip()) <= 64:
            raise ValueError("Invalid answer")
        if not a:
            if raw.strip().lower() not in ("infinitely many solutions", "no solution"):
                raise ValueError("Choose the solution-set description for a zero coefficient")
            correct = raw.strip().lower() == answer.lower()
            message = ("Correct solution-set classification." if correct else
                       "Compare the constants after the x term disappears.")
        else:
            value = rational(raw)
            correct = a*value+b == c
            message = ("Correct: exact substitution gives equality." if correct else
                       "Not yet: substituting your value does not make the two sides equal.")
        return {**base, "correct": correct, "message": message}
    if not a:
        steps = [{"equation": canonical_equation(a,b,c), "reason": "Original equation"},
                 {"equation": f"{b} = {c}", "reason": "Zero times any x is zero"},
                 {"equation": answer, "reason": "Compare the constants"}]
        evidence = {"kind":"constant-classification","left":str(b),"right":str(c),"equal":b == c}
    else:
        value = Fraction(c-b,a)
        if action == "derive":
            steps = [{"equation": canonical_equation(a,b,c), "reason": "Original equation"},
                     {"equation": f"{a}x = {c-b}", "reason": f"Subtract {b} from both sides"},
                     {"equation": f"x = {value}", "reason": f"Divide both sides by {a}"}]
        else:
            steps = [{"equation": canonical_equation(a,b,c), "reason": "Original equation"},
                     {"equation": f"x + ({Fraction(b,a)}) = {Fraction(c,a)}", "reason": f"Divide every term by {a} first"},
                     {"equation": f"x = {value}", "reason": f"Subtract {Fraction(b,a)} from both sides"}]
        evidence = {"kind":"exact-substitution","candidate":str(value),
                    "left":str(a*value+b),"right":str(c),"equal":a*value+b == c}
    return {**base, "steps": steps, "answer": answer, "verification_status": "verified",
            "evidence": evidence, "message": "Exact arithmetic agrees with the native solver."}
