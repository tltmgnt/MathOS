"""Scale-critical Sobolev and disjoint bubble benchmarks in R^4.

u_s(x)=a/s prod_i f((x_i-c_i)/s), f=(1-x^2)^2 on [-1,1],
zero otherwise. These C1 compactly supported functions are not PDE
solutions. Exact fourth powers and squared gradient energies avoid
floating point roots. The Sobolev constant is a nonsharp classical
bound, not an inferred constant from samples.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research.polynomial_forms import _same


def _mul(a,b):
    out=[Fraction(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):
            out[i+j]+=x*y
    return out


def _integral_power(a,n):
    p=[Fraction(1)]
    for _ in range(n):
        p=_mul(p,a)
    return sum((2*c/Fraction(i+1) for i,c in enumerate(p) if i%2==0),Fraction(0))


def _constants():
    f=[1,0,-2,0,1]
    df=[0,-4,0,4]
    l2=_integral_power(f,2)
    l4=_integral_power(f,4)
    deriv=_integral_power(df,2)
    return l2**4,l4**4,4*deriv*l2**3


def profile(amplitude,scale):
    a,s=map(rational,(amplitude,scale))
    if s<=0:
        raise ValueError("positive scale required")
    C2,C4,G=_constants()
    l2=a*a*s*s*C2
    l4=a**4*C4
    grad=a*a*G
    bound=Fraction(81,16)*grad**2
    if l4>bound:
        raise ArithmeticError("Sobolev bound failed")
    return {"schema":"critical-r4-bump/v1","amplitude":pack(a),"scale":pack(s),
            "l2_squared":pack(l2),"l4_fourth":pack(l4),
            "gradient_squared":pack(grad),"sobolev_fourth_bound":pack(bound),
            "scope":"C1 compactly supported tensor profile, not a PDE solution"}


def verify_profile(amplitude,scale,c):
    try:
        return _same(c,profile(amplitude,scale))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def bubbles(profiles,lip):
    """Disjoint-support sums. Each profile [center, amplitude, scale].
    Squared gradient and fourth-power measures add exactly; the
    respective Dirac approximation errors are bounded by L*s*mass.
    No quantization or classification of PDE bubbles is assumed.
    """
    L=rational(lip)
    if L<0 or type(profiles) is not list:
        raise ValueError("nonnegative Lipschitz bound and profile list required")
    rows=[]
    for p in profiles:
        if type(p) is not list or len(p)!=3 or type(p[0]) is not list or len(p[0])!=4:
            raise ValueError("expected four-dimensional center, amplitude, scale")
        center=list(map(rational,p[0]))
        c=profile(p[1],p[2])
        s=unpack(c["scale"])
        for x,t,_ in rows:
            if max(abs(i-j) for i,j in zip(center,x))<s+t:
                raise ValueError("profile supports overlap in positive volume")
        rows.append((center,s,c))
    l2=l4=grad=e4=eg=Fraction(0)
    out=[]
    for x,s,c in rows:
        m,g=unpack(c["l4_fourth"]),unpack(c["gradient_squared"])
        l2+=unpack(c["l2_squared"])
        l4+=m
        grad+=g
        e4+=L*s*m
        eg+=L*s*g
        out.append({"center":list(map(pack,x)),"profile":c,
                    "l4_atom_mass":pack(m),"gradient_atom_mass":pack(g)})
    return {"schema":"critical-disjoint-bubbles/v1","lip":pack(L),"profiles":out,
            "l2_squared":pack(l2),"l4_fourth":pack(l4),"gradient_squared":pack(grad),
            "l4_dirac_test_error":pack(e4),"gradient_dirac_test_error":pack(eg),
            "scope":"disjoint explicit profiles; no PDE energy quantization"}


def verify_bubbles(profiles,lip,c):
    try:
        return _same(c,bubbles(profiles,lip))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def cube_energy(amplitude,scale,radius):
    """Exact cumulative gradient energy in a centered l-infinity cube.
    The nonnegative density gives a monotone function of the radius.
    This is not a PDE monotonicity formula with a scale factor.
    """
    a,s,R=map(rational,(amplitude,scale,radius))
    if s<=0 or R<0:
        raise ValueError("positive scale and nonnegative radius required")
    z=min(Fraction(1),R/s)
    def square_integral(p):
        q=_mul(p,p)
        return sum((2*c*z**(i+1)/(i+1) for i,c in enumerate(q) if i%2==0),Fraction(0))
    energy=4*a*a*square_integral([0,-4,0,4])*square_integral([1,0,-2,0,1])**3
    total=unpack(profile(a,s)["gradient_squared"])
    if not 0<=energy<=total:
        raise ArithmeticError("invalid cumulative energy")
    return {"schema":"critical-cube-energy/v1","amplitude":pack(a),"scale":pack(s),
            "radius":pack(R),"energy":pack(energy),"total_energy":pack(total)}


def verify_cube(amplitude,scale,radius,c):
    try:
        return _same(c,cube_energy(amplitude,scale,radius))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def monotonicity(amplitude,scale,first,second):
    a,b=map(rational,(first,second))
    if b<a:
        raise ValueError("ordered radii required")
    x,y=cube_energy(amplitude,scale,a),cube_energy(amplitude,scale,b)
    diff=unpack(y["energy"])-unpack(x["energy"])
    if diff<0:
        raise ArithmeticError("cumulative energy decreased")
    return {"schema":"critical-cube-monotonicity/v1","first":x,"second":y,
            "annular_energy":pack(diff)}


def verify_monotonicity(amplitude,scale,first,second,c):
    try:
        return _same(c,monotonicity(amplitude,scale,first,second))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
