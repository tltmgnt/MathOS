"""Natural-rank reduction contracts and portable sparse division traces.

A trace is deterministically regenerated from a supplied operator and
verified ideal, not a historical audit log of the persistent reducer.
Independent replay checks every transition and the final exact witness.
"""
from remetheon.memory.theorem_memory import _digest
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research.operator_algebra import _decode, _encode, _key
from mathos.research.operator_ideal import (
    _basis, _divides, _sub, _shift_scale, verify_ideal, verify_reduction,
)
from mathos.research.operator_refinement import verify_transition
from mathos.research.higher_difference import _add_scaled


def leading_rank(pending, dimension, degree):
    """Embed graded lex order on degree <= D in natural numbers.

    Base D+1 encodes each exponent; the total degree is the more
    significant digit block. Empty support has rank zero. No artificial
    degree limit: D is the degree of the actual input operator.
    """
    if type(dimension) is not int or dimension < 1 or type(degree) is not int or degree < 0:
        raise ValueError("invalid rank parameters")
    if not pending:
        return 0
    m = max(pending, key=_key)
    charge_work(dimension+1)
    if len(m) != dimension or sum(m) > degree or any(e < 0 for e in m):
        raise ValueError("monomial exceeds rank domain")
    base = degree+1
    rank = sum(m)
    for e in m:
        rank = rank*base+e
    return rank+1


def _state(pending, quotients, remainder):
    return {"pending":_encode(pending), "quotients":[_encode(q) for q in quotients],
            "remainder":_encode(remainder)}


def _read_state(state, dimension):
    if type(state) is not dict or set(state) != {"pending","quotients","remainder"}:
        raise ValueError("invalid trace state")
    if type(state["quotients"]) is not list:
        raise ValueError("invalid trace quotients")
    return (_decode(state["pending"],dimension),
            [_decode(q,dimension) for q in state["quotients"]],
            _decode(state["remainder"],dimension))


def _step(basis, state, dimension, degree):
    pending, quotients, remainder = _read_state(state,dimension)
    before = (dict(pending),[dict(q) for q in quotients],dict(remainder))
    charge_work(1)
    lead = max(pending,key=_key)
    c = pending[lead]
    for i,g in enumerate(basis):
        gl = max(g,key=_key)
        if _divides(gl,lead):
            shift = _sub(lead,gl)
            factor = c/g[gl]
            _add_scaled(quotients[i],{shift:factor},1)
            _add_scaled(pending,_shift_scale(g,shift,factor),-1)
            break
    else:
        remainder[lead] = pending.pop(lead)
    if (not verify_transition(basis,before,(pending,quotients,remainder))
            or leading_rank(pending,dimension,degree) >= leading_rank(before[0],dimension,degree)):
        raise ValueError("invalid ranked division step")
    return _state(pending,quotients,remainder)


def _witness(problem,certificate,operator,state):
    return {"version":"operator-reduction/v1","problem":_digest(problem),
            "ideal":_digest(certificate),"operator":operator,
            "quotients":state["quotients"],"remainder":state["remainder"],
            "member":not state["remainder"]}


def verify_trace(problem,certificate,operator,trace):
    """Recheck all ordered states, rank descent, exact start and final witness."""
    if not verify_ideal(problem,certificate):
        return False
    if (type(trace) is not dict or set(trace) != {"version","problem","ideal","operator","states","witness"}
            or trace["version"] != "ranked-operator-trace/v1"
            or trace["problem"] != _digest(problem) or trace["ideal"] != _digest(certificate)
            or trace["operator"] != operator or type(trace["states"]) is not list
            or not trace["states"]):
        return False
    dimension=problem["variables"]
    try:
        source=_decode(operator,dimension)
        degree=max((sum(m) for m in source),default=0)
        basis=_basis(problem,certificate)
        initial=_state(source,[{} for _ in basis],{})
        if trace["states"][0] != initial:
            return False
        before=_read_state(initial,dimension)
        rank=leading_rank(before[0],dimension,degree)
        if len(trace["states"])-1 > rank:
            return False
        for state in trace["states"][1:]:
            charge_work(1)
            after=_read_state(state,dimension)
            next_rank=leading_rank(after[0],dimension,degree)
            if next_rank >= rank or not verify_transition(basis,before,after):
                return False
            before,rank=after,next_rank
        if before[0]:
            return False
        expected=_witness(problem,certificate,operator,trace["states"][-1])
        return trace["witness"]==expected and verify_reduction(problem,certificate,expected)
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError):
        return False


def build_trace(problem,certificate,operator,*,work_cap):
    """Construct a portable full-state trace under a renewable caller grant.

    This synchronous export restarts on denial. The persistent reduction
    itself remains resumable; a complete export can require a larger grant.
    """
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as allowance:
        try:
            if not verify_ideal(problem,certificate):
                raise ValueError("invalid ideal certificate")
            dimension=problem["variables"]
            source=_decode(operator,dimension)
            degree=max((sum(m) for m in source),default=0)
            basis=_basis(problem,certificate)
            states=[_state(source,[{} for _ in basis],{})]
            while states[-1]["pending"]:
                states.append(_step(basis,states[-1],dimension,degree))
            trace={"version":"ranked-operator-trace/v1","problem":_digest(problem),
                   "ideal":_digest(certificate),"operator":operator,"states":states,
                   "witness":_witness(problem,certificate,operator,states[-1])}
            if not verify_trace(problem,certificate,operator,trace):
                raise ValueError("trace replay failed")
            result={"status":"symbolic_trace_checked","trace":trace,
                    "initial_rank_hex":format(leading_rank(source,dimension,degree),"x"),
                    "steps":len(states)-1}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        usage=allowance.snapshot()
    return {**result,"usage":usage}
