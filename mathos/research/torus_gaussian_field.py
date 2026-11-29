"""Massive real Gaussian free field on the normalized period-2pi two-torus."""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same
from mathos.research import rational_cohomology as rc
from mathos.research.operator_states import _psd


def mass(mu):
    u=rational(mu)
    if not Q(1,16)<=u<=64:
        raise ValueError("squared mass in [1/16,64] required")
    return u


def modes(mu,N):
    return {(x,y):1/(mu+x*x+y*y) for x in range(-N,N+1) for y in range(-N,N+1)}


def estimates(mu,cutoff,exception_probability):
    u=mass(mu)
    N=cutoff
    e=rational(exception_probability)
    if type(N) is not int or not 1<=N<=128 or not 0<e<1:
        raise ValueError("cutoff 1..128 and probability in (0,1) required")
    A=modes(u,N)
    v=sum(A.values())
    # Each max-norm shell has 8r points, with r^2<=|k|^2<=2r^2.
    lower=sum(Q(8*r)/(u+2*r*r) for r in range(1,N+1))+1/u
    k=N.bit_length()-1
    upper=1/u+8*(k+2)
    if not lower<=v<=upper:
        raise ArithmeticError("variance shell bounds failed")
    budget=1/u+12
    return {"schema":"massive-torus-gff/v1","mass_squared":pack(u),"cutoff":N,
            "point_variance":pack(v),"point_variance_lower":pack(lower),
            "point_variance_upper":pack(upper),"h_minus_one_mean_squared_upper":pack(budget),
            "h_minus_one_tail_squared_upper":pack(Q(4,N*N)),
            "h_minus_two_tail_squared_upper":pack(Q(2,N**4)),
            "compact_h_minus_one_radius_squared":pack(budget/e),
            "exception_probability":pack(e),"ambient_space":"H^-2(T^2)",
            "point_variance_diverges":True}


def verify_estimates(mu,cutoff,exception_probability,c):
    try:
        return _same(c,estimates(mu,cutoff,exception_probability))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def covariance(mu,tests,cutoff):
    u=mass(mu)
    if type(cutoff) is not int or cutoff<0 or type(tests) is not list or not 1<=len(tests)<=32:
        raise ValueError("natural cutoff and 1..32 tests required")
    fs=[]
    for rows in tests:
        if type(rows) is not list or len(rows)>256:
            raise ValueError("bounded real Fourier test required")
        f={}
        for k,kind,c in rows:
            if type(k) is not list or len(k)!=2 or any(type(x) is not int for x in k):
                raise ValueError("integer frequency required")
            k=tuple(k)
            if k==(0,0):
                valid=kind=="constant"
            else:
                valid=k>tuple(-x for x in k) and kind in ("cos","sin")
            if not valid or (k,kind) in f:
                raise ValueError("canonical orthonormal real Fourier coordinate required")
            f[k,kind]=rational(c)
        fs.append(f)
    def gram(truncated):
        return rc.matrix(len(fs),len(fs),[[sum((a*g.get((k,s),0)/(u+k[0]**2+k[1]**2)
            for (k,s),a in f.items() if not truncated or max(map(abs,k))<=cutoff),Q(0))
            for g in fs] for f in fs])
    G,H=gram(False),gram(True)
    D=rc.matrix(len(fs),len(fs),[[x-y for x,y in zip(a,b)] for a,b in zip(G["entries"],H["entries"])])
    return {"schema":"massive-torus-gff-covariance/v1","cutoff":cutoff,
            "limit":rc._packed(G),"truncated":rc._packed(H),"omitted":rc._packed(D),
            "psd_witnesses":[_psd(A) for A in (G,H,D)]}


def verify_covariance(mu,tests,cutoff,c):
    try:
        return _same(c,covariance(mu,tests,cutoff))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
