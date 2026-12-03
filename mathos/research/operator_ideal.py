"""Exact rational annihilator-ideal certificates for polynomial differences.

The certificate checks generator soundness, standard-monomial border
closure, and independence of the corresponding polynomial images. Together
these prove completeness in Q[D_1,...,D_n] at the symbolic arithmetic
level. Mathlib independently checks individual annihilating identities,
not the completeness theorem or the Python algorithm.
"""
from fractions import Fraction

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract, _digest
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research.higher_difference import _add_scaled, _shift, _unpack, _pack
from mathos.research.operator_algebra import (
    _read, _key, _encode, _decode, _primitive, _translation_stencil,
    verify_relation, relation_graph,
)


def _divides(a, b):
    charge_work(len(a))
    return all(x <= y for x, y in zip(a, b))


def _add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def _sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def _shift_scale(poly, shift, coefficient):
    out = {}
    for m, c in poly.items():
        charge_work(1+len(m))
        if c*coefficient:
            out[_add(m, shift)] = c*coefficient
    return out


def _divide(poly, basis, dimension):
    """Multivariate division in graded lex order, with exact quotients."""
    pending, remainder = dict(poly), {}
    quotients = [{} for _ in basis]
    while pending:
        charge_work(1)
        lead = max(pending, key=_key)
        coefficient = pending[lead]
        for i, g in enumerate(basis):
            gl = max(g, key=_key)
            if not _divides(gl, lead):
                continue
            shift = _sub(lead, gl)
            factor = coefficient/g[gl]
            _add_scaled(quotients[i], {shift: factor}, 1)
            _add_scaled(pending, _shift_scale(g, shift, factor), -1)
            break
        else:
            remainder[lead] = pending.pop(lead)
    return quotients, remainder


def _action(polynomial, operator):
    """Compute an operator image by direct translation, not discovery rows."""
    out = {}
    for offset, c in _translation_stencil(operator).items():
        _add_scaled(out, _shift(polynomial, offset), c)
    return out


def _independent(polynomial, standard):
    rows = {}
    for m in standard:
        charge_work(1)
        col = {k:Fraction(c) for k,c in _action(polynomial, {m:1}).items()}
        for pivot in sorted(rows, reverse=True):
            charge_work(1)
            if pivot in col:
                _add_scaled(col, rows[pivot], -col[pivot])
        if not col:
            return False
        pivot = max(col)
        factor = col[pivot]
        rows[pivot] = {k:c/factor for k,c in col.items()}
    return True


def _monomials(raw, dimension):
    if type(raw) is not list:
        raise ValueError("invalid standard monomials")
    out = []
    for m in raw:
        charge_work(1+dimension)
        if (type(m) is not list or len(m) != dimension
                or any(type(e) is not int or e < 0 for e in m)):
            raise ValueError("invalid standard monomial")
        out.append(tuple(m))
    if out != sorted(set(out), key=_key):
        raise ValueError("noncanonical standard monomials")
    return out


def _basis(problem, certificate):
    dimension = problem["variables"]
    result = []
    for candidate in certificate["generators"]:
        charge_work(1)
        if not verify_relation(problem, candidate):
            raise ValueError("unsound ideal generator")
        result.append({m:Fraction(c) for m,c in
                       _unpack(candidate["operator"], dimension).items()})
    leads = [max(g, key=_key) for g in result]
    if leads != sorted(set(leads), key=_key):
        raise ValueError("noncanonical generator order")
    return result


def verify_ideal(problem, certificate):
    """Check a finite complete Groebner-basis certificate over Q.

    Sound generators imply I is contained in Ann(p). Standard monomials
    cover the quotient by I: the origin and every coordinate border are
    either standard or divisible by a leading monomial. The standard set
    is downward closed and contains no divisible monomial. Independence
    of its images under action on p proves the reverse inclusion.
    Consequently every annihilator reduces to zero, and the leading
    monomials describe the initial ideal. No sampling is involved.
    """
    p = _read(problem)
    if (type(certificate) is not dict or set(certificate) !=
            {"version","problem","generators","standard"}
            or certificate["version"] != "operator-ideal/v1"
            or certificate["problem"] != _digest(problem)
            or type(certificate["generators"]) is not list):
        return False
    dimension = problem["variables"]
    try:
        standard = _monomials(certificate["standard"], dimension)
        basis = _basis(problem, certificate)
        members = set(standard)
        leads = [max(g,key=_key) for g in basis]
        def covered(m):
            return any(_divides(l,m) for l in leads)
        zero = (0,)*dimension
        if not standard:
            return covered(zero)
        if zero not in members:
            return False
        for m in standard:
            if covered(m):
                return False
            for i in range(dimension):
                charge_work(dimension)
                child = list(m)
                child[i] += 1
                child = tuple(child)
                if child not in members and not covered(child):
                    return False
                if m[i]:
                    parent = list(m)
                    parent[i] -= 1
                    if tuple(parent) not in members:
                        return False
        return _independent(p, standard)
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError):
        return False


def certificate_from_research(research):
    """Export a completed Omega-060 search, then independently check it."""
    state,_ = research._load()
    if state["queue"]:
        raise ValueError("operator discovery is not exhausted")
    problem = research.problem
    dimension = problem["variables"]
    standard = [max(_decode(row["combo"],dimension),key=_key) for row in state["rows"]]
    generators = [entry["candidate"] for entry in state["relations"]]
    generators.sort(key=lambda c:_key(max(_unpack(c["operator"],dimension),key=_key)))
    certificate = {"version":"operator-ideal/v1","problem":_digest(problem),
                   "generators":generators,
                   "standard":[list(m) for m in sorted(standard,key=_key)]}
    if not verify_ideal(problem,certificate):
        raise ValueError("incomplete or unsound ideal certificate")
    return certificate


def reduce_operator(problem, certificate, operator):
    """Reduce a canonical rational operator and return exact division witness.

    Input/output polynomial encoding is the rational [powers,num,den]
    hexadecimal format. Membership here is symbolic, not kernel evidence.
    """
    if not verify_ideal(problem,certificate):
        raise ValueError("invalid ideal certificate")
    dimension = problem["variables"]
    source = _decode(operator,dimension)
    basis = _basis(problem,certificate)
    quotients,remainder = _divide(source,basis,dimension)
    return {"version":"operator-reduction/v1","problem":_digest(problem),
            "ideal":_digest(certificate),"operator":operator,
            "quotients":[_encode(q) for q in quotients],
            "remainder":_encode(remainder),
            "member":not remainder}


def verify_reduction(problem,certificate,witness):
    """Check exact quotient equation and irreducible standard remainder."""
    if not verify_ideal(problem,certificate):
        return False
    if (type(witness) is not dict or set(witness) !=
            {"version","problem","ideal","operator","quotients","remainder","member"}
            or witness["version"]!="operator-reduction/v1"
            or witness["problem"]!=_digest(problem)
            or witness["ideal"]!=_digest(certificate)
            or type(witness["member"]) is not bool):
        return False
    dimension = problem["variables"]
    try:
        source = _decode(witness["operator"],dimension)
        remainder = _decode(witness["remainder"],dimension)
        basis = _basis(problem,certificate)
        if (type(witness["quotients"]) is not list
                or len(witness["quotients"])!=len(basis)
                or witness["member"]!= (not remainder)):
            return False
        standard = set(_monomials(certificate["standard"],dimension))
        if not set(remainder)<=standard:
            return False
        result = dict(remainder)
        for g,raw in zip(basis,witness["quotients"]):
            for m,c in _decode(raw,dimension).items():
                _add_scaled(result,_shift_scale(g,m,c),1)
        return result==source
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError):
        return False


def prove_member(memory,problem,certificate,witness,*,work_cap,check_cap):
    """Kernel-check the primitive normalization of a nonzero ideal member.

    The generated theorem is a fresh exact polynomial identity; this
    is not a formal proof of the quotient or the ideal completeness.
    A zero operator needs no nonzero primitive relation and is reported
    separately. Prior generator admissions are not trusted or required.
    """
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
        try:
            if not verify_reduction(problem,certificate,witness) or not witness["member"]:
                raise ValueError("verified symbolic membership required")
            source = _decode(witness["operator"],problem["variables"])
            if not source:
                result = {"status":"zero_operator"}
            else:
                candidate = {"version":"difference-operator/v1","problem":_digest(problem),
                             "operator":_pack(_primitive(source))}
                goal = relation_graph(problem,candidate)
                claim = _contract(MATHLIB_PROFILE,goal)
                proof = memory.admit(goal,{"kind":"strategy","strategy":"ring"},profile=MATHLIB_PROFILE)
                item = memory.replay(proof)
                if (item["record"]["graph"]!=goal or item["record"]["profile"]!=MATHLIB_PROFILE
                        or item["evidence"].get("status")!="kernel_checked"
                        or any(item["evidence"].get(k)!=v for k,v in claim.items())):
                    raise ValueError("member replay mismatch")
                result = {"status":"kernel_checked","proof":proof,
                          "goal":claim["id"],"normalized_operator":candidate}
        except ResourceLimitError:
            result = {"status":"deferred","reason":"resource_limit"}
        except ReplayFailure as exc:
            result = {"status":"deferred","reason":"checker_"+exc.report.get("status","unknown")}
        usage = allowance.snapshot()
    return {**result,"usage":usage}
