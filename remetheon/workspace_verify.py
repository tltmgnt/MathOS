"""Exact rational verification of declared, reversible affine equation steps.

Not a general symbolic proof engine. All arithmetic uses Fraction, never eval.
"""
from fractions import Fraction
import re

MAX_STEPS = 12
MAX_SOURCE = 512
MAX_TOKENS = 160
MAX_DEPTH = 20
MAX_VALUE = 10**24
TOKEN = re.compile(r"[0-9]+|[x()+*/=\-]", re.ASCII)
SCALAR = re.compile(r"[+-]?[0-9]+(?:/[+-]?[0-9]+)?", re.ASCII)
ZERO = Fraction(0)
ONE = Fraction(1)


class Unsupported(ValueError):
    """Syntax or scope not supported by this verifier."""


def bounded(value):
    if abs(value.numerator) > MAX_VALUE or value.denominator > MAX_VALUE:
        raise Unsupported("Exact rational exceeds verifier bounds")
    return value


def scalar(text):
    if type(text) is not str or len(text) > 64 or not SCALAR.fullmatch(text.strip()):
        raise Unsupported("Use an integer or exact rational operand")
    parts = text.strip().split("/")
    n, d = int(parts[0]), int(parts[1]) if len(parts) == 2 else 1
    if not d:
        raise ZeroDivisionError("Division by zero")
    if abs(n) > MAX_VALUE or abs(d) > MAX_VALUE:
        raise Unsupported("Operand exceeds verifier bounds")
    return bounded(Fraction(n,d))


def pair(a,b):
    return bounded(a), bounded(b)


def plus(p,q):
    return pair(p[0]+q[0],p[1]+q[1])


def scale(p,k):
    return pair(p[0]*k,p[1]*k)


def product(p,q):
    if p[0] and q[0]:
        raise Unsupported("Variable products are outside affine scope")
    return pair(p[0]*q[1]+p[1]*q[0],p[1]*q[1])


def equation(source):
    if type(source) is not str or not 1 <= len(source.strip()) <= MAX_SOURCE:
        raise Unsupported("Equation missing or too long")
    tokens = []
    i = 0
    while i < len(source):
        if source[i] in " \t\r\n":
            i += 1
            continue
        m = TOKEN.match(source,i)
        if not m:
            raise Unsupported("Unsupported equation character or operator")
        token = m.group()
        if token.isdigit() and len(token) > 25:
            raise Unsupported("Integer exceeds verifier bounds")
        if tokens and tokens[-1].isdigit() and token.isdigit():
            raise Unsupported("Separate adjacent numbers with an operator")
        tokens.append(token)
        i = m.end()
        if len(tokens) > MAX_TOKENS:
            raise Unsupported("Too many equation tokens")
    tokens.append("")
    pos = 0

    def peek():
        return tokens[pos]

    def take(expected=None):
        nonlocal pos
        t = peek()
        if not t or (expected is not None and t != expected):
            raise Unsupported("Incomplete or malformed equation")
        pos += 1
        return t

    def atom(depth):
        if depth > MAX_DEPTH:
            raise Unsupported("Equation nested too deeply")
        t = take()
        if t.isdigit():
            return pair(ZERO,Fraction(int(t)))
        if t == "x":
            return ONE,ZERO
        if t == "(":
            p = expr(depth+1)
            take(")")
            return p
        if t in ("+","-"):
            return scale(atom(depth+1),ONE if t == "+" else -ONE)
        raise Unsupported("Expected number, x or grouped expression")

    def term(depth):
        p = atom(depth)
        while peek() in ("*","/","x","(") or peek().isdigit():
            op = take() if peek() in ("*","/") else "*"
            q = atom(depth)
            if op == "*":
                p = product(p,q)
            else:
                if q[0]:
                    raise Unsupported("Variable denominator is outside affine scope")
                if not q[1]:
                    raise ZeroDivisionError("Division by zero")
                p = scale(p,ONE/q[1])
        return p

    def expr(depth):
        p = term(depth)
        while peek() in ("+","-"):
            op = take()
            q = term(depth)
            p = plus(p,q if op == "+" else scale(q,-ONE))
        return p

    left = expr(0)
    take("=")
    right = expr(0)
    if peek():
        raise Unsupported("Expected exactly one equality")
    return left,right


def solution_set(eq):
    l,r = eq
    a,b = l[0]-r[0],r[1]-l[1]
    if a:
        return {"kind":"unique","value":str(bounded(b/a))}
    return {"kind":"all" if not b else "none"}


def normalized(eq):
    return [{"x":str(p[0]),"constant":str(p[1])} for p in eq]


def verify(payload):
    if (type(payload) is not dict or set(payload) != {"problem","steps"}
            or type(payload["steps"]) is not list or not 1 <= len(payload["steps"]) <= MAX_STEPS):
        raise ValueError("Provide one to twelve proof steps")
    original = equation(payload["problem"])
    solution = solution_set(original)
    before = original
    rows = []
    failed = None
    classified = False
    for i,step in enumerate(payload["steps"],1):
        if failed is not None:
            rows.append({"index":i,"status":"blocked","reason":"Earlier step not verified"})
            continue
        row = {"index":i}
        try:
            if type(step) is not dict or type(step.get("rule")) is not str:
                raise Unsupported("Malformed proof step")
            rule = step["rule"]
            if classified:
                raise Unsupported("Classification must be the final step")
            if rule == "classify":
                if set(step) != {"rule","equation"} or step["equation"] not in ("all","none"):
                    raise Unsupported("Classification must be all or none")
                actual = solution_set(before)
                if actual["kind"] != step["equation"] or actual["kind"] == "unique":
                    raise ArithmeticError("Incorrect solution-set classification")
                classified = True
                row.update(status="verified",rule=rule,evidence={"classification":actual})
            else:
                if rule not in ("simplify","swap","add","subtract","multiply","divide"):
                    raise Unsupported("Unsupported transformation rule")
                keys = {"rule","equation"} | ({"operand"} if rule not in ("simplify","swap") else set())
                if set(step) != keys:
                    raise Unsupported("Unexpected proof step fields")
                expected = before
                if rule == "swap":
                    expected = before[::-1]
                elif rule not in ("simplify","swap"):
                    k = scalar(step["operand"])
                    if rule in ("multiply","divide") and not k:
                        raise ZeroDivisionError("Multiplication or division by zero is not reversible")
                    if rule in ("add","subtract"):
                        expected = tuple(plus(p,(ZERO,k if rule=="add" else -k)) for p in before)
                    else:
                        expected = tuple(scale(p,k if rule=="multiply" else ONE/k) for p in before)
                after = equation(step["equation"])
                if after != expected:
                    row["evidence"] = {"before":normalized(before),"expected":normalized(expected),"actual":normalized(after)}
                    raise ArithmeticError("Declared operation does not produce both displayed sides")
                if solution_set(after) != solution:
                    raise ArithmeticError("Solution set changed")
                row.update(status="verified",rule=rule,evidence={
                    "before":normalized(before),"expected":normalized(expected),
                    "actual":normalized(after),"solution_set_preserved":True})
                before = after
        except Unsupported as error:
            failed = i
            row.update(status="unsupported",reason=str(error))
        except (ArithmeticError, ZeroDivisionError) as error:
            failed = i
            row.update(status="invalid",reason=str(error))
        rows.append(row)
    complete = failed is None and (classified or
        (solution["kind"]=="unique" and before[0]==(ONE,ZERO) and before[1][0]==ZERO))
    result = {"schema":"remetheon.affine-proof/1","steps":rows,"first_unverified_step":failed,
              "status":"verified-complete" if complete else "verified-incomplete" if failed is None else rows[failed-1]["status"],
              "scope":"Declared reversible affine transformations over exact rationals; completion uses normalized sides; not general proof certification"}
    # Do not reveal the answer after an incomplete or invalid learner attempt.
    if complete:
        result["solution_set"] = solution
    return result
