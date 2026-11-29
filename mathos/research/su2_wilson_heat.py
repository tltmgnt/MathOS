"""SU(2) exponential Wilson density: positive Bessel series and heat comparison.

w_beta(q) is proportional to exp(beta*q0), beta>0, Haar probability.
Labels j are twice spin. The multiplier is I_(j+1)(beta)/I_1(beta).
Classical Weyl integration and character formulas are dependencies.
"""
from fractions import Fraction as Q
from math import factorial
from mathos.research.analytic_intervals import Grid,rational,pack
from mathos.research.polynomial_forms import _same


def _params(beta,terms,bits):
    b=rational(beta)
    if not 0<b<=256 or type(terms) is not int or not 4<=terms<=1024 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("beta in (0,256], terms 4..1024 and bits 24..128 required")
    return b,Grid(bits)


def _bessel_scaled(b,n,terms):
    # I_n=(b/2)^n/n! times this series.
    z=b*b/4
    t=Q(1)
    s=t
    for k in range(1,terms):
        t*=z/(k*(n+k))
        s+=t
    first=t*z/(terms*(n+terms))
    ratio=z/((terms+1)*(n+terms+1))
    if ratio>=1:
        raise ValueError("series tail ratio not below one; increase terms")
    return s,s+first/(1-ratio)


def _multipliers(b,labels,terms,g):
    d=_bessel_scaled(b,1,terms)
    rows=[]
    for j in range(labels):
        if j==0:
            rows.append(g.box(1))
            continue
        n=_bessel_scaled(b,j+1,terms)
        factor=(b/2)**j/factorial(j+1)
        rows.append(g.box(factor*n[0]/d[1],min(Q(1),factor*n[1]/d[0])))
    return rows,d


def spectrum(beta,labels=12,terms=128,bits=64):
    b,g=_params(beta,terms,bits)
    if type(labels) is not int or not 1<=labels<=512:
        raise ValueError("1..512 retained labels required")
    rows,d=_multipliers(b,labels,terms,g)
    return {"schema":"su2-exponential-wilson-spectrum/v1","beta":pack(b),
            "terms":terms,"bits":bits,
            "haar_partition_interval":list(map(pack,g.box(*d))),
            "sectors":[{"label":j,"dimension":j+1,"multiplier":list(map(pack,r)),
                        "character_coefficient":list(map(pack,g.scale_by(r,j+1)))}
                       for j,r in enumerate(rows)],
            "scope":"full normalized single-plaquette exponential Wilson density; not coupled lattice asymptotic freedom"}


def verify_spectrum(beta,labels,terms,bits,c):
    try:
        return _same(c,spectrum(beta,labels,terms,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def asymptotic(beta,label,terms=128,bits=64):
    b,g=_params(beta,terms,bits)
    if b<=Q(3,4) or type(label) is not int or not 1<=label<=32:
        raise ValueError("beta>3/4 and label 1..32 required")
    j=label
    rows,_=_multipliers(b,j+1,terms,g)
    C=Q(j*(j+2),4)
    D=1-Q(3,4)/b
    # Under y=beta*(1-q0), relative to Gamma(3/2,1),
    # the density factor is sqrt(max(0,1-y/(2 beta))).
    # |E y-3/2| <= 3/(beta D), E y^2 <=15/(4D).
    # Markov polynomial derivative inequality bounds |f_j''|<=j^4.
    err=(Q(j*(j+2),3)*3+Q(15*j**4,8))/(b*b*D)
    heat=g.exp(g.box(-2*C/b))
    bound=err+2*C*C/(b*b)
    diff=g.sub(rows[j],heat)
    if diff[0]>bound or diff[1]<-bound:
        raise ArithmeticError("weak-coupling asymptotic enclosure disagrees")
    return {"schema":"su2-wilson-heat-asymptotic/v1","beta":pack(b),"label":j,
            "casimir":pack(C),"wilson_multiplier":list(map(pack,rows[j])),
            "heat_multiplier":list(map(pack,heat)),"first_order":pack(1-2*C/b),
            "first_order_error_upper":pack(err),"heat_error_upper":pack(min(Q(1),bound)),
            "gamma_normalization_lower":pack(D),
            "scope":"fixed representation weak-coupling asymptotic, single central law"}


def verify_asymptotic(beta,label,terms,bits,c):
    try:
        return _same(c,asymptotic(beta,label,terms,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _tail(b,N,copies):
    # S_(j+1)<=S_1 in positive scaled Bessel series.
    # Majorant for sum (j+1)^2 lambda_j^copies.
    f=(b/2)**N/factorial(N+1)
    ratio=Q(N+2,N+1)**2*(b/(2*(N+2)))**copies
    if ratio>=1:
        return None
    return (N+1)**2*f**copies/(1-ratio)


def _heat_tail(g,t,N):
    ratio=Q(N+2,N+1)**2/(1+t*Q(2*N+3,4))
    if ratio>=1:
        return None
    return (N+1)**2*g.exp(g.box(-t*Q(N*(N+2),4)))[1]/(1-ratio)


def blocking(beta,copies,labels=32,terms=128,bits=64):
    b,g=_params(beta,terms,bits)
    if type(copies) is not int or not 1<=copies<=512 or type(labels) is not int or not 2<=labels<=512:
        raise ValueError("copies 1..512 and labels 2..512 required")
    rows,_=_multipliers(b,labels,terms,g)
    t=2*copies/b
    total=Q(0)
    errors=[]
    for j,(l,h) in enumerate(rows):
        W=g.box(l**copies,h**copies)
        H=g.exp(g.box(-t*Q(j*(j+2),4)))
        e=min(Q(1),max(abs(W[0]-H[1]),abs(W[1]-H[0])))
        if j==0:
            e=Q(0)
        total+=(j+1)**2*e
        errors.append(pack(e))
    wtail=_tail(b,labels,copies)
    htail=_heat_tail(g,t,labels)
    bound=None if wtail is None or htail is None else total+wtail+htail
    return {"schema":"su2-wilson-convolution-heat-comparison/v1","beta":pack(b),
            "copies":copies,"heat_time":pack(t),"retained_labels":labels,
            "sector_error_upper":errors,"weighted_retained_error_upper":pack(total),
            "wilson_character_tail_upper":None if wtail is None else pack(wtail),
            "heat_character_tail_upper":None if htail is None else pack(htail),
            "uniform_density_error_upper":None if bound is None else pack(bound),
            "total_variation_upper":pack(1 if bound is None else min(1,bound/2)),
            "scope":"independent central convolutions; not coarse graining of general coupled 4D action"}


def verify_blocking(beta,copies,labels,terms,bits,c):
    try:
        return _same(c,blocking(beta,copies,labels,terms,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def multiscale(blocks,labels=32,terms=128,bits=64):
    """Compose independent central block laws at different couplings.

    Compare to the heat semigroup with additive time. TV contractivity
    gives a sum of block errors; a direct character estimate gives
    an independent bound. Neither is an interacting spatial RG map.
    """
    if type(blocks) is not list or not 1<=len(blocks)<=16:
        raise ValueError("1..16 [beta,copies] blocks required")
    g=Grid(bits)
    if any(type(row) is not list or len(row)!=2 for row in blocks):
        raise ValueError("expected [beta,copies]")
    from mathos.research.analytic_intervals import unpack
    records=[blocking(b,n,labels,terms,bits) for b,n in blocks]
    t=sum(unpack(r["heat_time"]) for r in records)
    rows=[_multipliers(rational(b),labels,terms,g)[0] for b,n in blocks]
    err=Q(0)
    for j in range(1,labels):
        W=g.box(1)
        for A,(_,n) in zip(rows,blocks):
            l,h=A[j]
            W=g.mul(W,g.box(l**n,h**n))
        H=g.exp(g.box(-t*Q(j*(j+2),4)))
        err+=(j+1)**2*min(1,max(abs(W[0]-H[1]),abs(W[1]-H[0])))
    tails=[unpack(r["wilson_character_tail_upper"]) for r in records
           if r["wilson_character_tail_upper"] is not None]
    ht=_heat_tail(g,t,labels)
    # Each other multiplier is <=1, so any single block tail majorizes
    # the full convolution tail.
    direct=None if not tails or ht is None else (err+min(tails)+ht)/2
    telescope=sum(unpack(r["total_variation_upper"]) for r in records)
    tv=min(Q(1),telescope) if direct is None else min(Q(1),telescope,direct)
    return {"schema":"su2-independent-multiscale-heat-comparison/v1",
            "blocks":records,"total_heat_time":pack(t),
            "telescoping_tv_upper":pack(min(1,telescope)),
            "direct_tv_upper":None if direct is None else pack(min(1,direct)),
            "total_variation_upper":pack(tv),
            "interacting_rg_certified":False}


def verify_multiscale(blocks,labels,terms,bits,c):
    try:
        return _same(c,multiscale(blocks,labels,terms,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
