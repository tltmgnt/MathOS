"""Concrete finite hypotheses for rational operator ideal completeness.

Export explicit coefficient left inverses and border reduction witnesses.
Kernel obligations establish each generator identity, each border equation,
and reconstruction of arbitrary coefficients by the concrete left inverse.
The abstract spanning theorem is not yet instantiated as a kernel theorem
about the entire executable ideal checker.
"""
from fractions import Fraction

from remetheon.memory.theorem_memory import _digest
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research.operator_algebra import _read, _key, relation_graph
from mathos.research.operator_ideal import (
    _action, _monomials, verify_ideal, reduce_operator, verify_reduction,
)
from mathos.research.operator_refinement import quotient_graph
from mathos.research.kernel_operator_trace import KernelTraceResearch
from mathos.research.rational_operator_trace import _RationalGraph


def _matrix(problem, ideal):
    p = _read(problem)
    standard = _monomials(ideal["standard"], problem["variables"])
    columns = [_action(p,{m:1}) for m in standard]
    support = sorted({m for col in columns for m in col},key=_key)
    matrix = []
    for m in support:
        charge_work(len(columns)+1)
        matrix.append([Fraction(col.get(m,0)) for col in columns])
    return support,matrix


def _left_inverse(matrix, n):
    """Exact row elimination with augmented identity, retaining a witness."""
    m=len(matrix)
    rows=[list(row)+[Fraction(i==j) for j in range(m)]
          for i,row in enumerate(matrix)]
    charge_work(m*(m+n)+1)
    for col in range(n):
        pivot=next((i for i in range(col,m) if rows[i][col]),None)
        if pivot is None:
            raise ValueError("dependent standard images")
        rows[col],rows[pivot]=rows[pivot],rows[col]
        factor=rows[col][col]
        charge_work(m+n)
        rows[col]=[v/factor for v in rows[col]]
        for i in range(m):
            charge_work(1)
            if i!=col and rows[i][col]:
                factor=rows[i][col]
                charge_work(m+n)
                rows[i]=[a-factor*b for a,b in zip(rows[i],rows[col])]
    return [row[n:] for row in rows[:n]]


def _encode_matrix(matrix):
    return [[[format(v.numerator,"x"),format(v.denominator,"x")] for v in row]
            for row in matrix]


def _decode_matrix(raw,n,m):
    if type(raw) is not list or len(raw)!=n:
        raise ValueError("invalid inverse row count")
    result=[]
    for row in raw:
        if type(row) is not list or len(row)!=m:
            raise ValueError("invalid inverse column count")
        charge_work(m+1)
        result.append([Fraction(int(a,16),int(b,16)) for a,b in row])
    if _encode_matrix(result)!=raw:
        raise ValueError("noncanonical inverse entries")
    return result


def _border(problem,ideal):
    d=problem["variables"]
    standard=set(_monomials(ideal["standard"],d))
    if not standard:
        return [(0,)*d]
    border=set()
    for m in standard:
        for i in range(d):
            charge_work(d)
            child=list(m)
            child[i]+=1
            if tuple(child) not in standard:
                border.add(tuple(child))
    return sorted(border,key=_key)


def _operator(m):
    return [[list(m),"1","1"]]


def verify_hypotheses(problem,ideal,certificate):
    """Validate supplied left inverse by multiplication, not elimination."""
    if not verify_ideal(problem,ideal):
        return False
    if (type(certificate) is not dict or set(certificate)!=
            {"version","problem","ideal","support","inverse","border"}
            or certificate["version"]!="ideal-hypotheses/v1"
            or certificate["problem"]!=_digest(problem)
            or certificate["ideal"]!=_digest(ideal)):
        return False
    try:
        support,A=_matrix(problem,ideal)
        if certificate["support"]!=[list(m) for m in support]:
            return False
        n=len(ideal["standard"])
        L=_decode_matrix(certificate["inverse"],n,len(support))
        for i in range(n):
            for j in range(n):
                charge_work(len(support)+1)
                if sum(L[i][k]*A[k][j] for k in range(len(support)))!=int(i==j):
                    return False
        border=_border(problem,ideal)
        if type(certificate["border"]) is not list or len(certificate["border"])!=len(border):
            return False
        for m,w in zip(border,certificate["border"]):
            charge_work(1)
            if w.get("operator")!=_operator(m) or not verify_reduction(problem,ideal,w):
                return False
        return True
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,AttributeError):
        return False


def build_hypotheses(problem,ideal,*,work_cap):
    """Export an explicit finite certificate; synchronous on resource denial."""
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as allowance:
        try:
            if not verify_ideal(problem,ideal):
                raise ValueError("invalid ideal")
            support,A=_matrix(problem,ideal)
            L=_left_inverse(A,len(ideal["standard"]))
            border=[reduce_operator(problem,ideal,_operator(m))
                    for m in _border(problem,ideal)]
            c={"version":"ideal-hypotheses/v1","problem":_digest(problem),
               "ideal":_digest(ideal),"support":[list(m) for m in support],
               "inverse":_encode_matrix(L),"border":border}
            if not verify_hypotheses(problem,ideal,c):
                raise ValueError("ideal hypothesis certificate mismatch")
            result={"status":"symbolic_hypotheses_checked","certificate":c,
                    "rank":len(L),"border_count":len(border)}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        usage=allowance.snapshot()
    return {**result,"usage":usage}


def _reconstruction_graph(A,L,i,n):
    """For arbitrary rational coefficient vector v, (L A v)_i = v_i."""
    g=_RationalGraph(n)
    def dot(coefficients,terms):
        return g.sum([g.mul(g.rational(c),t) for c,t in zip(coefficients,terms) if c])
    images=[dot(row,g.variables) for row in A]
    return g.equality(dot(L[i],images),g.variables[i])


def hypothesis_count(ideal,certificate):
    return len(ideal["generators"])+len(certificate["border"])+len(ideal["standard"])


def _obligation(problem,ideal,certificate,index):
    count=hypothesis_count(ideal,certificate)
    if type(index) is not int or not 0<=index<count:
        raise ValueError("invalid hypothesis obligation index")
    generators=ideal["generators"]
    if index<len(generators):
        return {"kind":"generator_soundness","strategy":"ring",
                "graph":relation_graph(problem,generators[index])}
    index-=len(generators)
    border=certificate["border"]
    if index<len(border):
        return {"kind":"border_spanning","strategy":"ring",
                "graph":quotient_graph(problem,ideal,border[index])}
    index-=len(border)
    support,A=_matrix(problem,ideal)
    n=len(ideal["standard"])
    L=_decode_matrix(certificate["inverse"],n,len(support))
    return {"kind":"coefficient_reconstruction","strategy":"rational_ring",
            "graph":_reconstruction_graph(A,L,index,n)}


def hypothesis_obligation(problem,ideal,certificate,index):
    if not verify_hypotheses(problem,ideal,certificate):
        raise ValueError("invalid ideal hypotheses certificate")
    return _obligation(problem,ideal,certificate,index)


class IdealHypothesisResearch(KernelTraceResearch):
    """Separate persistent obligation cursor; portable certificate is payload.

    Reuses the exact trace cursor and conjunction constructor, with an
    empty operator slot and the hypothesis certificate in the trace slot.
    The inherited trace digest thus binds this certificate, not a division
    trace. Historical progress is never a fresh verification claim.
    """
    _schema="ideal-hypotheses-research/v1"

    def __init__(self,memory,problem,ideal,certificate):
        super().__init__(memory,problem,ideal,[],certificate)

    def _validate(self):
        if not verify_hypotheses(self.problem,self.certificate,self.trace):
            raise ValueError("invalid ideal hypotheses certificate")
        return hypothesis_count(self.certificate,self.trace)

    def _goal(self,index):
        return _obligation(self.problem,self.certificate,self.trace,index)
