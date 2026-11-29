"""Massive Gaussian spectral interpolation on odd periodic square lattices.

Physical period 2*pi*L and spacing a=2*pi*L/N. Fourier covariance
is normalized in the orthonormal torus basis. c>=0 adds an irrelevant
positive fourth-order stencil; no reflection claim for that stencil.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack
from mathos.research.zeta_li_spectral import _pi
from mathos.research.polynomial_forms import _same


def _params(mu,L,N,c,bits):
    u,L,c=map(rational,(mu,L,c))
    if not Q(1,16)<=u<=64 or not Q(1,16)<=L<=64 or not 0<=c<=4:
        raise ValueError("mass squared and period scale in [1/16,64], stencil in [0,4]")
    if type(N) is not int or not 3<=N<=1000001 or N%2!=1 or type(bits) is not int or not 32<=bits<=128:
        raise ValueError("odd lattice size 3..1000001 and precision 32..128 required")
    return u,L,c,Grid(bits)


def _symbol(g,pi,L,N,k,c):
    if not k:
        return g.box(0)
    # lambda=(N/(pi L))^2 sin^2(pi*k/N).
    sine,_=g.trig(g.scale_by(pi,Q(k,N)))
    p=Q(k)/L
    a=g.scale_by(pi,2*L/N)
    a2=g.square(a)
    den=g.square(g.scale_by(pi,L/N))
    d=g.div(g.square(sine),den)
    d=max(d[0],p*p/4),min(d[1],p*p)
    if d[0]>d[1]:
        raise ArithmeticError("sine dispersion bounds disagree")
    return g.add(d,g.scale_by(g.mul(a2,g.square(d)),c))


def mode(mu,L,N,frequency,stencil=0,bits=64):
    u,L,c,g=_params(mu,L,N,stencil,bits)
    if type(frequency) is not list or len(frequency)!=2 or any(type(k) is not int or 2*abs(k)>=N for k in frequency):
        raise ValueError("resolved two-dimensional frequency required")
    pi=_pi(g)
    a=g.scale_by(pi,2*L/N)
    p2=sum((Q(k)/L)**2 for k in frequency)
    fourth=sum((Q(k)/L)**4 for k in frequency)
    d=g.add(*[_symbol(g,pi,L,N,k,c) for k in frequency])
    den=g.add(g.box(u),d)
    cov=g.div(g.box(1),den)
    cont=1/(u+p2)
    # |lambda_c-p^2| <= (1/12+c)*a^2*sum p_i^4.
    # lambda_c >= p^2/4, so denominator product >= (u+p^2)^2/4.
    error=4*(Q(1,12)+c)*(8*L/N)**2*fourth/(u+p2)**2
    lo=max(Q(0),cov[0],cont-error)
    hi=min(cov[1],cont+error,1/u)
    if lo>hi:
        raise ArithmeticError("covariance comparison failed")
    return {"schema":"periodic-gaussian-lattice-mode/v1","mass_squared":pack(u),
            "period_scale":pack(L),"sites_per_axis":N,"frequency":frequency[:],
            "stencil":pack(c),"spacing_interval":list(map(pack,a)),
            "dispersion_interval":list(map(pack,d)),"lattice_covariance_interval":list(map(pack,(lo,hi))),
            "continuum_covariance":pack(cont),"absolute_covariance_error_upper":pack(error),
            "scope":"free massive scalar, resolved spectral modes only"}


def verify_mode(mu,L,N,frequency,stencil,bits,c):
    try:
        return _same(c,mode(mu,L,N,frequency,stencil,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def distribution(mu,N,low_cutoff,stencil=0):
    u,L,c,g=_params(mu,1,N,stencil,64)
    K=low_cutoff
    if type(K) is not int or not 1<=K or 2*K>=N:
        raise ValueError("positive resolved low-frequency cutoff required")
    # Common real Fourier Gaussian coordinates, spectral interpolation.
    # (sqrt(a)-sqrt(b))^2 <= |a-b|. On low modes the
    # covariance error is at most 4*(1/12+c)*(8/N)^2.
    low=4*(Q(1,12)+c)*Q(64,N*N)*(1+8*K)
    # High modes: covariance <=4/|k|^2 for lattice and
    # <=1/|k|^2 for continuum. H^-1 squared tail <=20/K^2.
    tail=Q(20,K*K)
    return {"schema":"gaussian-torus-distributional-scaling/v1","mass_squared":pack(u),
            "sites_per_axis":N,"low_cutoff":K,"stencil":pack(c),
            "low_mean_squared_error_upper":pack(low),"high_mean_squared_error_upper":pack(tail),
            "h_minus_one_mean_squared_error_upper":pack(low+tail),
            "uniform_lattice_h_minus_one_second_moment_upper":pack(1/u+48),
            "common_continuum_limit":True,
            "reflection_positivity_claim_for_improved_stencil":False}


def verify_distribution(mu,N,low_cutoff,stencil,c):
    try:
        return _same(c,distribution(mu,N,low_cutoff,stencil))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
