"""Parabolic rescaling and periodic discrete self-similarity diagnostics.

Scaling is the integer covering of the same normalized torus, not a
local blowup zoom on R^3. The analytic implications of the exact
arithmetic identities are documented in NS_MULTISCALE.md.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_continuation as cont
from mathos.research import navier_stokes_cascade as cascade
from mathos.research.navier_stokes_concentration import _cutoff,_split
from mathos.research.navier_stokes_critical import _homogeneous,_mean_zero


def _factor(d):
    if type(d) is not int or d<1:
        raise ValueError("positive integer covering factor required")
    return d


def _scale(f,d,power):
    return {(tuple(d*x for x in k),j):ns._vscale(v,d**(power+2*j))
            for (k,j),v in f.items()}


def rescale(approximation,factor):
    """v_d(t,x)=d*v(d^2*t,d*x) on the fixed periodic domain."""
    return cont._rows(_scale(local._read(approximation),_factor(factor),1))


def inverse_rescale(approximation,factor):
    """Invert the covering only for fields supported on the covering lattice."""
    d=_factor(factor)
    f=local._read(approximation)
    if any(any(x%d for x in k) for k,j in f):
        raise ValueError("field does not descend through the covering")
    return cont._rows({(tuple(x//d for x in k),j):
                       ns._vscale(v,Fraction(1,d**(1+2*j)))
                       for (k,j),v in f.items()})


def _scaled_balance(a,b,d):
    return all(unpack(b[k])==d*d*unpack(v) for k,v in a.items())


def certify(approximation,viscosity,horizon,factor,cutoffs):
    """Check residual covariance, energy/flux scaling and critical tails.

    A cutoff N in the scaled field corresponds to floor(N/d)
    in the original. Cutoffs passed here refer to the scaled field.
    """
    d=_factor(factor)
    nu,T=map(rational,(viscosity,horizon))
    if nu<=0 or T<=0 or type(cutoffs) is not list:
        raise ValueError("positive viscosity, horizon and cutoff list required")
    cuts=[_cutoff(n) for n in cutoffs]
    if len(set(cuts))!=len(cuts):
        raise ValueError("duplicate cutoff")
    v=_mean_zero(local._read(approximation))
    w=_scale(v,d,1)
    r=local._residual(v,nu)
    wr=local._residual(w,nu)
    if wr!=_scale(r,d,3):
        raise ArithmeticError("full residual covariance failed")
    S=T/(d*d)
    base=cascade.certify(approximation,nu,T,sorted({n//d for n in cuts}))
    scaled=cascade.certify(cont._rows(w),nu,S,cuts)
    if not _scaled_balance(base["total"],scaled["total"],d):
        raise ArithmeticError("total balance scaling failed")
    lookup={b["cutoff"]:b for b in base["cutoff_balances"]}
    tails=[]
    for c in scaled["cutoff_balances"]:
        n=c["cutoff"]
        a=lookup[n//d]
        if (unpack(c["flux_to_high"])!=d*d*unpack(a["flux_to_high"])
                or any(not _scaled_balance(a[side],c[side],d) for side in ("low","high"))):
            raise ArithmeticError("cutoff balance scaling failed")
        x=_homogeneous(_split(v,n//d)[1],-1,T)
        y=_homogeneous(_split(w,n)[1],-1,S)
        if x!=y:
            raise ArithmeticError("critical tail scaling failed")
        tails.append({"scaled_cutoff":n,"original_cutoff":n//d,
                      "critical_polynomial_tail_bound":pack(x)})
    if _homogeneous(v,-1,T)!=_homogeneous(w,-1,S):
        raise ArithmeticError("critical norm scaling failed")
    return {"version":"ns-parabolic-scaling/v1","factor":d,
            "original":base,"scaled":scaled,"original_residual":local._pack(r),
            "scaled_residual":local._pack(wr),"critical_tail_bounds":tails,
            "critical_polynomial_bound":pack(_homogeneous(v,-1,T)),
            "status":"scaling_identities"}


def verify(approximation,viscosity,horizon,factor,cutoffs,c):
    try:
        return c==certify(approximation,viscosity,horizon,factor,cutoffs)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def rescale_chain(initial,viscosity,steps,certificate,factor):
    """Transport a checked order-zero continuation chain under dilation.

    The order-zero Wiener norm scales by d, T by d^-2 and H by d^-1.
    Replaying rather than copying the certificate checks every slab.
    """
    d=_factor(factor)
    if not cont.verify_chain(initial,viscosity,0,steps,certificate):
        raise ValueError("valid order-zero chain required")
    # Only the actually inspected prefix is transported. A failed
    # inspected slab is included and must remain inconclusive.
    n=len(certificate["steps"])
    scaled_initial=rescale(initial,d)
    scaled_steps=[{"approximation":rescale(s["approximation"],d),
                   "horizon":str(rational(s["horizon"])/(d*d)),
                   "radius":str(rational(s["radius"])*d),
                   "smoothing":str(rational(s["smoothing"])/d)}
                  for s in steps[:n]]
    w=cont.chain(scaled_initial,viscosity,0,scaled_steps)
    if (w["status"]!=certificate["status"] or
            unpack(w["covered_until"])*d*d!=unpack(certificate["covered_until"]) or
            unpack(w["endpoint_error"])!=d*unpack(certificate["endpoint_error"])):
        raise ArithmeticError("continuation scaling failed")
    for a,b in zip(certificate["steps"],w["steps"]):
        x,y=a["certificate"],b["certificate"]
        if (x["status"]!=y["status"] or
                x["nominal"]["contraction_factor"]!=y["nominal"]["contraction_factor"] or
                unpack(y["robust_defect"])!=d*unpack(x["robust_defect"])):
            raise ArithmeticError("slab scaling failed")
    return {"version":"ns-rescaled-chain/v1","factor":d,"original":certificate,
            "scaled_initial":scaled_initial,"scaled_steps":scaled_steps,"scaled":w}


def verify_rescaled_chain(initial,viscosity,steps,certificate,factor,c):
    try:
        return c==rescale_chain(initial,viscosity,steps,certificate,factor)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def recurrence_gap(initial,viscosity,order,steps,certificate,earlier,later,factor,lower_norm):
    """Exclude a fixed-torus amplified spatial recurrence on checked endpoints.

    Endpoint 0 is initial data; endpoint i>0 is the end of slab i-1.
    A supplied nonnegative rational lower bound on the earlier exact L2
    norm is verified using the approximation and its error. For order>=1,
    energy nonincrease gives ||u_later-d*u_earlier(d x)||_2 >= (d-1)*lower.
    The actual endpoint mismatch also has an independent enclosure.
    """
    d=_factor(factor)
    if d<2 or type(order) is not int or order<1:
        raise ValueError("factor >=2 and at least one derivative required")
    if not cont.verify_chain(initial,viscosity,order,steps,certificate):
        raise ValueError("valid continuation chain required")
    endpoints=[(local._initial(initial),Fraction(0),Fraction(0))]
    for record,step in zip(certificate["steps"],steps):
        c=record["certificate"]
        if c["status"]!="certified_slab":
            break
        T=unpack(record["end"])-unpack(record["start"])
        endpoints.append((cont._endpoint(step["approximation"],T),
                          unpack(c["outgoing_error"]),unpack(record["end"])))
    if (type(earlier) is not int or type(later) is not int or
            not 0<=earlier<later<len(endpoints)):
        raise ValueError("ordered endpoints within successful prefix required")
    a,e,t=endpoints[earlier]
    b,f,s=endpoints[later]
    L=rational(lower_norm)
    A=sum((ns._norm2(v) for v in a.values()),Fraction(0))
    if L<0 or (L>0 and (L+e)**2>A):
        raise ValueError("unproved earlier norm lower bound")
    diff=dict(b)
    for key,v in _scale(a,d,1).items():
        local._accumulate(diff,key,ns._vscale(v,-1))
    D=sum((ns._norm2(v) for v in diff.values()),Fraction(0))
    err=f+d*e
    # sqrt(D)>err is an independent exact geometric exclusion test.
    geometric=D>err*err
    gap=(d-1)*L
    return {"version":"ns-periodic-recurrence-gap/v1","chain":certificate,
            "earlier":earlier,"later":later,"earlier_time":pack(t),"later_time":pack(s),
            "factor":d,"earlier_nominal_norm_squared":pack(A),
            "earlier_error":pack(e),"later_error":pack(f),"earlier_norm_lower":pack(L),
            "nominal_mismatch_squared":pack(D),"mismatch_uncertainty":pack(err),
            "energy_gap_lower":pack(gap),"geometric_exclusion":geometric,
            "status":"recurrence_excluded" if gap>0 or geometric else "inconclusive",
            "scope":"fixed_torus_integer_covering_only"}


def verify_recurrence_gap(initial,viscosity,order,steps,certificate,earlier,later,factor,lower_norm,c):
    try:
        return c==recurrence_gap(initial,viscosity,order,steps,certificate,
                                 earlier,later,factor,lower_norm)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
