"""Direct rational semantics and concrete denominator-clearing obligations.

The original natural-number trace obligations remain unchanged. A new
research profile proves rational identities at arbitrary rational inputs,
and explicit per-state bridges to the scaled signed-half expressions.
The translator is not a formally verified sparse-data decoder.
"""
from fractions import Fraction
from math import lcm

from remetheon.proof_analysis.research_cost import charge_work
from mathos.research.operator_algebra import _decode
from mathos.research.operator_ideal import _basis
from mathos.research.operator_trace import verify_trace
from mathos.research.kernel_operator_trace import KernelTraceResearch, _Graph, _components


class _RationalGraph(_Graph):
    def __init__(self, dimension):
        super().__init__()
        self.typ = self.const("Rat")
        self.variables = [self.emit("var", binder=i) for i in range(dimension)]

    def integer(self, n):
        value = self.emit("app", fn=self.const("Nat.cast"), args=[self.num(abs(n))])
        value = self.emit("ascribe", left=value, right=self.typ)
        if n < 0:
            value = self.emit("app", fn=self.const("Neg.neg"), args=[value])
        return value

    def rational(self, c):
        c = Fraction(c)
        numerator = self.integer(c.numerator)
        return (numerator if c.denominator == 1 else
                self.binary("HDiv.hDiv", numerator, self.integer(c.denominator)))

    def sum(self, terms):
        return self.total(terms) if terms else self.integer(0)

    def monomial(self, powers):
        term = self.integer(1)
        for x,k in zip(self.variables,powers):
            while k:
                charge_work(1)
                if k % 2:
                    term = self.mul(term,x)
                k //= 2
                if k:
                    x = self.mul(x,x)
        return term

    def polynomial(self, poly):
        return self.sum([self.mul(self.rational(c),self.monomial(m))
                         for m,c in sorted(poly.items())])

    def state(self, state, basis):
        d = len(self.variables)
        terms = [self.polynomial(_decode(state[k],d)) for k in ("pending","remainder")]
        if len(state["quotients"]) != len(basis):
            raise ValueError("state quotient count mismatch")
        for raw,g in zip(state["quotients"],basis):
            terms.append(self.mul(self.polynomial(_decode(raw,d)),self.polynomial(g)))
        return self.sum(terms)

    def equality(self, left, right):
        root = self.emit("eq",left=left,right=right)
        for i in reversed(range(len(self.variables))):
            root = self.emit("forall",binder=i,domain=self.typ,body=root)
        return self.finish(root)


def _bridge(state,basis,d):
    """D * eval(state) = positive(state) - negative(state) over Rat.

    Left retains quotient polynomial products, while the right expands
    the separately derived coefficient products and signed integer halves.
    This is an exact universal identity, not a finite evaluation sample.
    """
    terms = list(_components(state,basis,d))
    scale = 1
    for c,_ in terms:
        charge_work(1)
        scale = lcm(scale,c.denominator)
    g = _RationalGraph(d)
    left = g.mul(g.integer(scale),g.state(state,basis))
    positive,negative = [],[]
    for c,monomials in terms:
        value = scale*c
        if value.denominator != 1 or not value:
            raise ValueError("invalid integer clearing coefficient")
        term = g.integer(abs(value.numerator))
        for m in monomials:
            term = g.mul(term,g.monomial(m))
        (positive if value > 0 else negative).append(term)
    right = g.binary("HSub.hSub",g.sum(positive),g.sum(negative))
    return g.equality(left,right)


def _equality(before,after,basis,d):
    g = _RationalGraph(d)
    return g.equality(g.state(before,basis),g.state(after,basis))


def rational_obligation_count(trace):
    return 2*len(trace["states"])


def _rational_obligation(problem,certificate,trace,index):
    states=trace["states"]
    d=problem["variables"]
    if type(index) is not int or not 0<=index<rational_obligation_count(trace):
        raise ValueError("invalid rational obligation index")
    basis=_basis(problem,certificate)
    if index<len(states):
        kind="state_denominator_bridge"
        graph=_bridge(states[index],basis,d)
    elif index<2*len(states)-1:
        edge=index-len(states)
        kind="rational_conservation"
        graph=_equality(states[edge],states[edge+1],basis,d)
    else:
        kind="rational_quotient_equation"
        graph=_equality(states[0],states[-1],basis,d)
    return {"kind":kind,"graph":graph,"strategy":"rational_ring"}


def rational_obligation(problem,certificate,operator,trace,index):
    if not verify_trace(problem,certificate,operator,trace):
        raise ValueError("invalid portable trace")
    return _rational_obligation(problem,certificate,trace,index)


class RationalTraceResearch(KernelTraceResearch):
    """Separate persistent proof cursor for the direct rational semantics.

    It reuses the exact admission and replay lifecycle and is compatible
    with composed_operator_trace.compose_trace. The original project
    identity and obligation order are not modified.
    """
    _schema="rational-trace/v1"

    def _validate(self):
        if not verify_trace(self.problem,self.certificate,self.operator,self.trace):
            raise ValueError("invalid portable trace")
        return rational_obligation_count(self.trace)

    def _goal(self,index):
        return _rational_obligation(self.problem,self.certificate,self.trace,index)
