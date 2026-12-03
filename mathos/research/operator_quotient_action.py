"""Finite rational coordinate-action matrices for a certified operator ideal.

Each column is the remainder of a coordinate multiple of a standard
monomial, obtained from explicit border witnesses. Independently check
the intertwining of the coordinate matrices with actual polynomial
differences, the origin image, and commutation. Concrete universal
rational kernel obligations accompany the finite algebraic certificate.
This is not yet a verified Lean representation of the full quotient ring.
"""
from fractions import Fraction

from remetheon.memory.theorem_memory import _digest
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research.operator_algebra import _read, _decode
from mathos.research.operator_ideal import _action, _monomials
from mathos.research.operator_ideal_hypotheses import (
    verify_hypotheses, _encode_matrix, _decode_matrix,
    hypothesis_count, _obligation as hypothesis_obligation,
)
from mathos.research.higher_difference import _add_scaled, _shift
from mathos.research.kernel_operator_trace import KernelTraceResearch
from mathos.research.rational_operator_trace import _RationalGraph


def _data(problem,ideal,hypotheses):
    d=problem["variables"]
    standard=_monomials(ideal["standard"],d)
    lookup={m:i for i,m in enumerate(standard)}
    borders={tuple(w["operator"][0][0]):_decode(w["remainder"],d)
             for w in hypotheses["border"]}
    origin=(0,)*d
    unit=[Fraction(m==origin) for m in standard]
    if origin not in lookup and borders.get(origin)!={}:
        raise ValueError("missing zero-dimensional origin witness")
    matrices=[]
    n=len(standard)
    for axis in range(d):
        charge_work(n*n+1)
        C=[[Fraction(0) for _ in standard] for _ in standard]
        for j,m in enumerate(standard):
            child=list(m)
            child[axis]+=1
            child=tuple(child)
            remainder={child:Fraction(1)} if child in lookup else borders[child]
            for k,c in remainder.items():
                charge_work(1)
                C[lookup[k]][j]=c
        matrices.append(C)
    return standard,unit,matrices


def _images(problem,standard):
    p=_read(problem)
    return [_action(p,{m:1}) for m in standard]


def _combine(images,coefficients):
    out={}
    for image,c in zip(images,coefficients):
        if c:
            _add_scaled(out,image,c)
    return out


def _product(A,B):
    n=len(A)
    out=[]
    for i in range(n):
        row=[]
        for j in range(n):
            charge_work(n+1)
            row.append(sum((A[i][k]*B[k][j] for k in range(n)),Fraction(0)))
        out.append(row)
    return out


def verify_action(problem,ideal,hypotheses,certificate):
    """Independently check all finite coordinate-action identities."""
    if not verify_hypotheses(problem,ideal,hypotheses):
        return False
    if (type(certificate) is not dict or set(certificate)!=
            {"version","problem","ideal","hypotheses","origin","matrices"}
            or certificate["version"]!="operator-quotient-action/v1"
            or certificate["problem"]!=_digest(problem)
            or certificate["ideal"]!=_digest(ideal)
            or certificate["hypotheses"]!=_digest(hypotheses)):
        return False
    try:
        standard,unit,expected=_data(problem,ideal,hypotheses)
        n=len(standard)
        d=problem["variables"]
        if type(certificate["matrices"]) is not list or len(certificate["matrices"])!=d:
            return False
        matrices=[_decode_matrix(raw,n,n) for raw in certificate["matrices"]]
        if matrices!=expected or certificate["origin"]!=_encode_matrix([unit])[0]:
            return False
        images=_images(problem,standard)
        if _combine(images,unit)!=_read(problem):
            return False
        for axis,C in enumerate(matrices):
            shift=[int(i==axis) for i in range(d)]
            for j,image in enumerate(images):
                charge_work(1)
                delta=_add_scaled(_shift(image,shift),image,-1)
                if _combine(images,[row[j] for row in C])!=delta:
                    return False
            for B in matrices[:axis]:
                if _product(C,B)!=_product(B,C):
                    return False
        return True
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError):
        return False


def build_action(problem,ideal,hypotheses,*,work_cap):
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as allowance:
        try:
            if not verify_hypotheses(problem,ideal,hypotheses):
                raise ValueError("invalid ideal hypotheses")
            standard,unit,matrices=_data(problem,ideal,hypotheses)
            c={"version":"operator-quotient-action/v1","problem":_digest(problem),
               "ideal":_digest(ideal),"hypotheses":_digest(hypotheses),
               "origin":_encode_matrix([unit])[0],
               "matrices":[_encode_matrix(C) for C in matrices]}
            if not verify_action(problem,ideal,hypotheses,c):
                raise ValueError("coordinate action certificate mismatch")
            result={"status":"symbolic_action_checked","certificate":c,
                    "dimension":len(standard),"coordinates":len(matrices)}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        usage=allowance.snapshot()
    return {**result,"usage":usage}


def _origin_graph(problem,images,unit):
    g=_RationalGraph(problem["variables"])
    left=g.sum([g.mul(g.rational(c),g.polynomial(image))
                for c,image in zip(unit,images) if c])
    return g.equality(left,g.polynomial(_read(problem)))


def _intertwining_graph(problem,images,C,axis,j):
    d=problem["variables"]
    g=_RationalGraph(d)
    left=g.sum([g.mul(g.rational(row[j]),g.polynomial(image))
                for row,image in zip(C,images) if row[j]])
    unshifted=g.polynomial(images[j])
    # Use a direct translated polynomial expression, not a pre-expanded
    # difference coefficient vector. All binders remain the original ones.
    original=list(g.variables)
    g.variables[axis]=g.add(original[axis],g.integer(1))
    translated=g.polynomial(images[j])
    g.variables=original
    return g.equality(left,g.binary("HSub.hSub",translated,unshifted))


def _commute_graph(A,B,i,n):
    g=_RationalGraph(n)
    def row_eval(row,terms):
        return g.sum([g.mul(g.rational(c),v) for c,v in zip(row,terms) if c])
    av=[row_eval(row,g.variables) for row in A]
    bv=[row_eval(row,g.variables) for row in B]
    return g.equality(row_eval(A[i],bv),row_eval(B[i],av))


def action_count(problem,ideal,hypotheses):
    n=len(ideal["standard"])
    d=problem["variables"]
    return hypothesis_count(ideal,hypotheses)+1+d*n+(d*(d-1)//2)*n


def _obligation(problem,ideal,hypotheses,certificate,index):
    count=action_count(problem,ideal,hypotheses)
    if type(index) is not int or not 0<=index<count:
        raise ValueError("invalid action obligation index")
    prefix=hypothesis_count(ideal,hypotheses)
    if index<prefix:
        return hypothesis_obligation(problem,ideal,hypotheses,index)
    index-=prefix
    standard,unit,matrices=_data(problem,ideal,hypotheses)
    d,n=problem["variables"],len(standard)
    if index==0:
        kind="origin_image"
        graph=_origin_graph(problem,_images(problem,standard),unit)
    elif index<=d*n:
        axis,j=divmod(index-1,n)
        kind="coordinate_intertwining"
        graph=_intertwining_graph(problem,_images(problem,standard),matrices[axis],axis,j)
    else:
        offset=index-1-d*n
        pair,i=divmod(offset,n)
        # Lexicographic enumeration by the second (larger) coordinate.
        b=1
        while pair>=b:
            charge_work(1)
            pair-=b
            b+=1
        kind="coordinate_commutation"
        graph=_commute_graph(matrices[pair],matrices[b],i,n)
    return {"kind":kind,"strategy":"rational_ring","graph":graph}


def action_obligation(problem,ideal,hypotheses,certificate,index):
    if not verify_action(problem,ideal,hypotheses,certificate):
        raise ValueError("invalid quotient action certificate")
    return _obligation(problem,ideal,hypotheses,certificate,index)


class QuotientActionResearch(KernelTraceResearch):
    """Durable exact ideal and coordinate-action obligation bundle."""
    _schema="quotient-action-research/v1"

    def __init__(self,memory,problem,ideal,hypotheses,certificate):
        super().__init__(memory,problem,ideal,[],
                         {"hypotheses":hypotheses,"action":certificate})

    def _validate(self):
        if not verify_action(self.problem,self.certificate,self.trace["hypotheses"],
                             self.trace["action"]):
            raise ValueError("invalid quotient action certificate")
        return action_count(self.problem,self.certificate,self.trace["hypotheses"])

    def _goal(self,index):
        return _obligation(self.problem,self.certificate,self.trace["hypotheses"],
                           self.trace["action"],index)
