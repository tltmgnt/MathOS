"""Typed routing and replay for the seven Millennium research domains.

Domain evidence is deliberately distinct from Lean kernel theorem evidence.
Only reviewed operation contracts can select an engine. No raw code, theorem
text, arbitrary callable, or worker-supplied verdict can enter admission.
"""
import json
from dataclasses import dataclass

from remetheon.memory.theorem_memory import _json, _digest
from mathos.research import (
    navier_stokes_continuation as continuation,
    pnp_circuit_engine as circuit, riemann_engine as zeta,
    navier_stokes_engine as fluid, bsd_engine as elliptic,
    rational_ideals as ideals, rational_cohomology as coh,
    projective_hodge as hodge, yang_mills_engine as gauge,
    finite_spectral_gap as spectral, poincare_engine as topo,
)


@dataclass(frozen=True)
class Route:
    domain: str
    keys: tuple
    produce: object
    check: object
    observation: object


def _cohomology(facets):
    dims,d=coh.simplicial_cochains(facets)
    return coh.cohomology(dims,d)


def _verify_cohomology(facets,c):
    dims,d=coh.simplicial_cochains(facets)
    return coh.verify_cohomology(dims,d,c)


def _membership(n,g,target):
    b=ideals.groebner(n,g)
    return {"basis":b,"membership":ideals.membership(n,g,target,b)}


def _verify_membership(n,g,target,c):
    return set(c)=={"basis","membership"} and ideals.verify_membership(
        n,g,target,c["basis"],c["membership"])


def _zeta(s,t,terms,bits,method):
    return zeta.enclose_zeta(s,t,terms=terms,bits=bits,method=method)


def _verify_zeta(s,t,terms,bits,method,c):
    return (c["terms"]==terms and c["bits"]==bits and c["method"]==method
            and zeta.verify_zeta(s,t,c))


def _fluid(modes,rows,nu,orders):
    return fluid.certify(modes,rows,nu,orders=orders)


def _verify_fluid(modes,rows,nu,orders,c):
    return c["orders"]==orders and fluid.verify(modes,rows,nu,c)


def _verify_continuation_audit(initial, viscosity, order, radius, data_scope, candidate):
    expected = continuation.continuation_audit(initial, viscosity, order, radius, data_scope)
    return _json(candidate) == _json(expected)


def _verify_chain_tail(initial, viscosity, order, steps, radius, candidate):
    expected = continuation.chain_tail_audit(initial, viscosity, order, steps, radius)
    return _json(candidate) == _json(expected)


def _transform(facets,moves,target):
    c=topo.transform(facets,moves)
    if not topo.verify_transform(facets,target,c):
        raise ValueError("transformation does not match requested endpoint")
    return c


def _verify_transform(facets,moves,target,c):
    return ([s["move"] for s in c["steps"]]==moves and
            topo.verify_transform(facets,target,c))


def _status(c):
    return c["status"]


# The operation ID specifies exact semantics and therefore the domain.
# No automatic translation of arbitrary natural-language claims is implied.
_ROUTES={
    "circuit.sat_compare":Route("pnp",("left","right"),circuit.compare,
                                circuit.verify_comparison,_status),
    "circuit.anf_compare":Route("pnp",("left","right"),circuit.compare_algebraic,
                                circuit.verify_algebraic_comparison,_status),
    "circuit.bounds":Route("pnp",("circuit",),circuit.algebraic_certificate,
                           circuit.verify_algebraic,lambda c:c["bounds"]),
    "zeta.enclosure":Route("riemann",("sigma","t","terms","bits","method"),_zeta,_verify_zeta,_status),
    "prime.count":Route("riemann",("n",),zeta.prime_count,zeta.verify_prime_count,lambda c:c["count"]),
    "fluid.chain_tail_audit":Route("navier_stokes",("initial","viscosity","order","steps","radius"),
                                  continuation.chain_tail_audit,_verify_chain_tail,_status),
    "fluid.continuation_audit":Route("navier_stokes",
                                    ("initial","viscosity","order","radius","data_scope"),
                                    continuation.continuation_audit,
                                    _verify_continuation_audit,_status),
    "fluid.instantaneous":Route("navier_stokes",("modes","rows","viscosity","orders"),
                                _fluid,_verify_fluid,_status),
    "elliptic.scalar":Route("bsd",("curve","n","point"),elliptic.scalar_certificate,
                            elliptic.verify_scalar,lambda c:c["result"]),
    "elliptic.local":Route("bsd",("curve","prime"),elliptic.local_factor,
                           elliptic.verify_local,lambda c:c["trace"]),
    "elliptic.coefficient":Route("bsd",("curve","factors"),elliptic.coefficients,
                                 elliptic.verify_coefficients,lambda c:c["coefficient"]),
    "elliptic.nontorsion":Route("bsd",("curve","point","primes"),elliptic.nontorsion_certificate,
                                elliptic.verify_nontorsion,_status),
    "ideal.membership":Route("hodge",("variables","generators","target"),_membership,
                             _verify_membership,lambda c:c["membership"]["status"]),
    "cohomology.simplicial":Route("hodge",("facets",),_cohomology,_verify_cohomology,
                                  lambda c:[r["betti"] for r in c["degrees"]]),
    "hodge.cycles":Route("hodge",("dimensions","codimension","terms"),hodge.cycle_certificate,
                         hodge.verify_cycles,lambda c:c["cycles"]),
    "gauge.action":Route("yang_mills",("colors","shape","links"),gauge.action,
                         gauge.verify_action,lambda c:c["action"]),
    "gauge.covariance":Route("yang_mills",("colors","shape","links","gauges"),gauge.gauge_certificate,
                             gauge.verify_gauge,lambda c:c["after"]["action"]),
    "gauge.finite_gap":Route("yang_mills",("colors","shape","links","delta"),spectral.lattice_gap,
                             spectral.verify_lattice_gap,_status),
    "topology.manifold":Route("poincare",("facets",),topo.manifold,topo.verify_manifold,
                              lambda c:c["f_vector"]),
    "topology.sphere":Route("poincare",("facets",),topo.sphere_certificate,topo.verify_sphere,_status),
    "topology.move":Route("poincare",("facets","moves","target"),_transform,_verify_transform,
                          lambda c:c["end"]),
}


def catalog():
    return {op:{"domain":r.domain,"arguments":list(r.keys)}
            for op,r in _ROUTES.items()}


def _data(value):
    """Strict JSON values, without float rounding or arbitrary objects."""
    pending=[value]
    while pending:
        x=pending.pop()
        if type(x) is dict:
            if any(type(k) is not str for k in x):
                raise ValueError("object keys must be strings")
            pending.extend(x.values())
        elif type(x) is list:
            pending.extend(x)
        elif x is not None and type(x) not in (str,int,bool):
            raise ValueError("expected exact JSON data")
    return json.loads(_json(value))


def request(operation,arguments):
    if type(operation) is not str or operation not in _ROUTES:
        raise ValueError("unknown research operation")
    r=_ROUTES[operation]
    if type(arguments) is not dict or set(arguments)!=set(r.keys):
        raise ValueError("operation arguments do not match contract")
    return {"version":"domain-obligation/v1","operation":operation,
            "domain":r.domain,"arguments":_data(arguments)}


def _contract(body):
    if type(body) is not dict or set(body)!={"version","operation","domain","arguments"}:
        raise ValueError("invalid domain obligation")
    if request(body["operation"],body["arguments"])!=body:
        raise ValueError("wrong domain or contract version")
    r=_ROUTES[body["operation"]]
    return r,[body["arguments"][k] for k in r.keys]


def obligation_id(body):
    _contract(body)
    return _digest(body)


def compute(body):
    """Generate candidate data; a worker result is never itself admission."""
    r,args=_contract(body)
    return _data(r.produce(*args))


def verify(body,candidate):
    """Return typed replay evidence or None; never a Lean proof.

    An inconclusive observation can be replay-valid but is not a resolved
    mathematical claim. A failed spectral-gap attempt has no certificate.
    """
    try:
        r,args=_contract(body)
        c=_data(candidate)
        if not r.check(*args,c):
            return None
        observation=_data(r.observation(c))
        resolved=not (type(observation) is str and observation in
                      {"unresolved","inconclusive","denominator_unresolved","no_positive_sector"})
        return {"version":"domain-evidence/v1","obligation":obligation_id(body),
                "assurance":"domain_replayed_not_kernel","domain":r.domain,
                "operation":body["operation"],"observation":observation,
                "resolved":resolved,"certificate":c}
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError):
        return None


def followups(body,evidence):
    """Only replayed evidence can generate these typed research hypotheses.

    A follow-up is an obligation, never a proof of its conclusion.
    No implicit cross-domain theorem substitution.
    """
    if type(evidence) is not dict or "certificate" not in evidence:
        raise ValueError("missing evidence")
    if verify(body,evidence["certificate"])!=evidence:
        raise ValueError("follow-up requires replayed evidence")
    op=body["operation"]
    args=body["arguments"]
    if op in ("topology.manifold","topology.sphere"):
        yield request("cohomology.simplicial",{"facets":args["facets"]})
    elif op=="circuit.anf_compare":
        # Different exact strategy on the same problem, explicitly scheduled.
        yield request("circuit.sat_compare",args)
    elif op=="zeta.enclosure" and evidence["observation"]=="inconclusive":
        yield request(op,{**args,"terms":2*args["terms"],"bits":2*args["bits"]})
