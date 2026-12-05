"""Supplemental algebra practice, not Academy assessment or accreditation."""
from fractions import Fraction

from remetheon.workspace_tutor import tutor, rational, canonical_equation

SKILLS = ("isolate", "divide", "signed", "fraction", "classify")
MAX_INDEX = 59


def exercise(skill, index):
    if skill not in SKILLS or type(index) is not int or not 0 <= index <= MAX_INDEX:
        raise ValueError("Unknown skill or practice index")
    n = index + 1
    if skill == "isolate":
        a,b,c = 1, 2+n%9, n+2+n%9
    elif skill == "divide":
        a,b,c = 2+n%8, 0, (2+n%8)*n
    elif skill == "signed":
        a,b = -(2+n%8), -(3+n%7)
        c = a*(-n)+b
    elif skill == "fraction":
        a,b = 2+n%8, 1+n%7
        c = a*n+1+b
    else:
        a,b = 0,n
        c = b if index%2==0 else b+1
    return a,b,c


def practice(payload):
    if type(payload) is not dict or not {"action","skill","index"} <= set(payload):
        raise ValueError("Invalid practice request")
    action,skill,index = (payload[k] for k in ("action","skill","index"))
    if action not in ("exercise","hint","grade"):
        raise ValueError("Unknown practice action")
    expected = {"action","skill","index"} | ({"answer"} if action=="grade" else set())
    if set(payload) != expected:
        raise ValueError("Unexpected fields")
    a,b,c = exercise(skill,index)
    problem = canonical_equation(a,b,c)
    base = {"action":action,"skill":skill,"index":index,"problem":problem}
    if action=="exercise":
        return base
    if action=="hint":
        result = tutor({"problem":problem,"action":"hint","level":3 if skill == "divide" else 2})
        return {**base,"message":result["message"]}
    result = tutor({"problem":problem,"action":"check-answer","answer":payload["answer"]})
    pattern = "none"
    if not result["correct"]:
        if not a:
            pattern = "constant-comparison"
        else:
            value = rational(payload["answer"])
            if b and value == Fraction(c+b,a):
                pattern = "possible-sign-error"
            elif a!=1 and value == c-b:
                pattern = "possible-missed-division"
            elif b and value == Fraction(c,a):
                pattern = "possible-missed-constant"
            else:
                pattern = "other-incorrect"
    return {**base,"correct":result["correct"],"pattern":pattern,
            "message":result["message"]}
