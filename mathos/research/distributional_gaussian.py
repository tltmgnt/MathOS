"""A distribution-valued Gaussian benchmark: white noise on the circle.

Use the real orthonormal Fourier basis for normalized Haar measure,
one constant and a sine/cosine pair at each positive frequency.
Independent standard real Gaussian coefficients give white noise.
All computed bounds are rational; no random samples certify tightness.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same
from mathos.research import rational_cohomology as rc
from mathos.research.operator_states import _psd


def _nat(n):
    if type(n) is not int or n<0:
        raise ValueError("nonnegative integer frequency required")
    return n


def _test(rows):
    if type(rows) is not list:
        raise ValueError("finite Fourier test list required")
    a={}
    for row in rows:
        if type(row) is not list or len(row)!=3:
            raise ValueError("expected [frequency,kind,coefficient]")
        k=_nat(row[0])
        kind=row[1]
        if type(kind) is not str or kind not in (("constant",) if k==0 else ("cos","sin")) or (k,kind) in a:
            raise ValueError("invalid or duplicate real Fourier coordinate")
        a[k,kind]=rational(row[2])
    return {k:v for k,v in a.items() if v}


def covariance(tests,cutoff):
    """Exact joint Gaussian covariance on finitely supported tests."""
    N=_nat(cutoff)
    if type(tests) is not list:
        raise ValueError("test list required")
    fs=list(map(_test,tests))
    def gram(K):
        return rc.matrix(len(fs),len(fs),[[sum((v*g.get(k,0) for k,v in f.items()
                                                 if k[0]<=K),Fraction(0))
                                          for g in fs] for f in fs])
    G=gram(max((k[0] for f in fs for k in f),default=0))
    H=gram(N)
    D=rc.matrix(len(fs),len(fs),[[x-y for x,y in zip(a,b)]
                                  for a,b in zip(G["entries"],H["entries"])])
    return {"schema":"white-noise-cylinder-covariance/v1","cutoff":N,
            "tests":[[[k,kind,pack(v)] for (k,kind),v in sorted(f.items())] for f in fs],
            "limit_covariance":rc._packed(G),"truncated_covariance":rc._packed(H),
            "error_covariance":rc._packed(D),"limit_psd":_psd(G),"error_psd":_psd(D)}


def verify_covariance(tests,cutoff,c):
    try:
        return _same(c,covariance(tests,cutoff))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def tightness(exception_probability):
    """E||W_N||_{H^-1}^2 <= 1+2 sum_{k>=1} k^-2 <=5.
    Closed H^-1 balls are compact in H^-2 by Fourier tail control.
    Markov gives a single compact set capturing every truncation.
    The same estimate applies to the limit, by monotone convergence.
    """
    e=rational(exception_probability)
    if not 0<e<1:
        raise ValueError("exception probability strictly between zero and one required")
    return {"schema":"white-noise-prokhorov-tightness/v1",
            "exception_probability":pack(e),"h_minus_one_mean_squared_upper":pack(5),
            "compact_ball_radius_squared":pack(5/e),
            "ambient_space":"H^-2(circle)","compact_set":"closed H^-1 ball in H^-2",
            "uniform_over_all_fourier_cutoffs":True,
            "scope":"explicit scalar white noise; not gauge fields"}


def verify_tightness(exception_probability,c):
    try:
        return _same(c,tightness(exception_probability))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def strong_limit(cutoff,lip,tolerance):
    """Couple all projections with the same Gaussian coordinates.
    E||W-W_N||_{H^-2}^2 <= 2/(3N^3) by integral comparison.
    Cauchy-Schwarz gives a bounded Lipschitz test error <= L sqrt(tail).
    Check the squared bound against tolerance squared without roots.
    """
    N=_nat(cutoff)
    L,e=map(rational,(lip,tolerance))
    if N<1 or L<0 or e<=0:
        raise ValueError("positive cutoff/tolerance and nonnegative Lipschitz constant required")
    tail=Fraction(2,3*N**3)
    err=L*L*tail
    return {"schema":"white-noise-strong-coupling-limit/v1","cutoff":N,
            "lip":pack(L),"tolerance":pack(e),"mean_squared_tail_upper":pack(tail),
            "test_error_squared_upper":pack(err),"strict_tolerance_met":err<e*e,
            "scope":"mean-square H^-2 convergence of explicit coupled projections"}


def verify_limit(cutoff,lip,tolerance,c):
    try:
        return _same(c,strong_limit(cutoff,lip,tolerance))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def compact_modulus(radius_squared,cutoff):
    """Deterministic H^-1 ball tail in H^-2: squared <= R^2/(1+(N+1)^2)."""
    R=rational(radius_squared)
    N=_nat(cutoff)
    if R<0:
        raise ValueError("nonnegative squared radius required")
    return {"schema":"negative-sobolev-compact-tail/v1","radius_squared":pack(R),
            "cutoff":N,"projection_rank":2*N+1,
            "h_minus_two_tail_squared_upper":pack(R/(1+(N+1)**2))}


def verify_compact(radius_squared,cutoff,c):
    try:
        return _same(c,compact_modulus(radius_squared,cutoff))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
