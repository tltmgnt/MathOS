"""Exact energy-transfer and flux certificates for Fourier-time NS candidates.

Transfer is positive into the receiving band. The nonlinear term is
not truncated before taking the residual. Enclosures of exact-path
flux require a replayed robust continuation chain in order >= 1.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_continuation as cont
from mathos.research.navier_stokes_concentration import _cutoff,_high
from mathos.research.navier_stokes_vorticity import _pair,_end_norm


def _level(k):
    return max(map(abs,k)).bit_length()-1  # mean is its own band (-1)


def _add(table,key,value):
    if value:
        table[key]=table.get(key,Fraction(0))+value


def _transfers(v,T,cutoffs):
    """Accumulate signed (mediator, donor, receiver) shell transfer.

    Leray projection can be omitted in this pairing because the
    receiving coefficient is divergence free. All signed modes enter.
    """
    by_mode={}
    for (k,j),z in v.items():
        by_mode.setdefault(k,[]).append((j,z))
    tr={}
    flux={n:Fraction(0) for n in cutoffs}
    reverse={n:Fraction(0) for n in cutoffs}
    for (p,j),a in v.items():
        for (q,i),b in v.items():
            k=tuple(x+y for x,y in zip(p,q))
            if k not in by_mode:
                continue
            scalar=ns._i(ns._dot(q,a))
            if scalar==ns._Z:
                continue
            term=tuple(ns._mul(scalar,z) for z in b)
            value=-sum((ns._inner(z,term)*T**(j+i+h+1)/(j+i+h+1)
                        for h,z in by_mode[k]),Fraction(0))
            _add(tr,(_level(p),_level(q),_level(k)),value)
            for n in cutoffs:
                if _high(k,n) and not _high(q,n):
                    flux[n]+=value
                elif _high(q,n) and not _high(k,n):
                    reverse[n]+=value
    tr={k:v for k,v in tr.items() if v}
    if any(v!=-tr.get((p,k,q),0) for (p,q,k),v in tr.items()):
        raise ArithmeticError("shell antisymmetry failed")
    if any(flux[n]!=-reverse[n] for n in cutoffs):
        raise ArithmeticError("cutoff exchange antisymmetry failed")
    return tr,flux


def _balance(v,r,T,nu,nonlinear):
    start=_end_norm(v,Fraction(0))/2
    end=_end_norm(v,T)/2
    diss=nu*_pair(v,v,T,True)
    defect=_pair(v,r,T)
    if end-start+diss!=nonlinear+defect:
        raise ArithmeticError("energy transfer balance failed")
    return {"initial_energy":pack(start),"final_energy":pack(end),
            "viscous_dissipation":pack(diss),"residual_work":pack(defect),
            "nonlinear_input":pack(nonlinear)}


def certify(approximation,viscosity,horizon,cutoffs):
    """Exact time-integrated exchanges and residual-aware energy balances."""
    nu,T=map(rational,(viscosity,horizon))
    if nu<=0 or T<=0 or type(cutoffs) is not list:
        raise ValueError("positive viscosity, horizon and cutoff list required")
    cuts=[_cutoff(n) for n in cutoffs]
    if len(set(cuts))!=len(cuts):
        raise ValueError("duplicate cutoff")
    v=local._read(approximation)
    r=local._residual(v,nu)
    tr,flux=_transfers(v,T,cuts)
    bands={}
    for key,z in v.items():
        bands.setdefault(_level(key[0]),{})[key]=z
    incoming={s:Fraction(0) for s in bands}
    for (p,q,k),a in tr.items():
        incoming[k]+=a
    shell=[{"level":s,**_balance(f,r,T,nu,incoming[s])}
           for s,f in sorted(bands.items())]
    crossings=[]
    for n in cuts:
        hi={key:z for key,z in v.items() if _high(key[0],n)}
        lo={key:z for key,z in v.items() if not _high(key[0],n)}
        crossings.append({"cutoff":n,"flux_to_high":pack(flux[n]),
                          "low":_balance(lo,r,T,nu,-flux[n]),
                          "high":_balance(hi,r,T,nu,flux[n])})
    return {"version":"ns-energy-cascade/v1","approximation":local._pack(v),
            "viscosity":pack(nu),"horizon":pack(T),"cutoffs":cuts,
            "transfers":[{"mediator":p,"donor":q,"receiver":k,"energy":pack(a)}
                         for (p,q,k),a in sorted(tr.items())],
            "shell_balances":shell,"cutoff_balances":crossings,
            "total":_balance(v,r,T,nu,Fraction(0)),
            "status":"approximation_balance"}


def verify(approximation,viscosity,horizon,cutoffs,c):
    try:
        return c==certify(approximation,viscosity,horizon,cutoffs)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def continuation_flux(initial,viscosity,order,steps,certificate,cutoffs):
    """Enclose exact integrated nonlinear flux on a certified mild prefix.

    For s>=1, F_N(w)=-<Q_N w,(w dot grad)w> is a bounded
    trilinear expression on the order-s Wiener space. On a slab
    with both norms <=U and path difference <=e, the error is
    at most 3*T*U^2*e. No extrapolation beyond the checked prefix.
    """
    if type(order) is not int or order<1:
        raise ValueError("flux enclosure requires at least one derivative")
    if type(cutoffs) is not list:
        raise ValueError("cutoff list required")
    cuts=[_cutoff(n) for n in cutoffs]
    if len(set(cuts))!=len(cuts) or not cont.verify_chain(initial,viscosity,order,steps,certificate):
        raise ValueError("distinct cutoffs and replayable chain required")
    totals={n:Fraction(0) for n in cuts}
    uncertainty=Fraction(0)
    records=[]
    for record,step in zip(certificate["steps"],steps):
        c=record["certificate"]
        if c["status"]!="certified_slab":
            break
        T=unpack(record["end"])-unpack(record["start"])
        e=unpack(c["outgoing_error"])
        U=unpack(c["uniform_norm_bound"])
        error=3*T*U*U*e
        diagnostic=certify(step["approximation"],viscosity,T,cuts)
        for crossing in diagnostic["cutoff_balances"]:
            totals[crossing["cutoff"]]+=unpack(crossing["flux_to_high"])
        uncertainty+=error
        records.append({"index":record["index"],"diagnostic":diagnostic,
                        "flux_error_bound":pack(error)})
    bounds=[]
    for n in cuts:
        x=totals[n]
        bounds.append({"cutoff":n,"nominal_flux":pack(x),
                       "interval":[pack(x-uncertainty),pack(x+uncertainty)],
                       "direction":"forward" if x>uncertainty else
                                   "inverse" if x<-uncertainty else "undetermined"})
    return {"version":"ns-continuation-flux/v1","chain":certificate,
            "covered_until":certificate["covered_until"],"slabs":records,
            "total_uncertainty":pack(uncertainty),"fluxes":bounds,
            "scope":"certified_mild_prefix_only"}


def verify_continuation_flux(initial,viscosity,order,steps,certificate,cutoffs,c):
    try:
        return c==continuation_flux(initial,viscosity,order,steps,certificate,cutoffs)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
