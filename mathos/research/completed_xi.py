"""Entire completed xi from the theta Mellin integral.

The classical Poisson identity supplies the analytic continuation.
Integrate on [1,T] by exact rational Taylor quadrature, using Cauchy
bounds on disks of radius 1/2, and bound both infinite tails.
No floating-point quadrature or sampled functional equation proof.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack,pack_box
from mathos.research.zeta_li_spectral import _pi,_log
from mathos.research.zeta_rectangles import _add,_mul,_scale
from mathos.research.polynomial_forms import _same


def _point(g,s,t):
    return g.box(s),g.box(t)


def _integral(g,w,v,pi,N,T,degree):
    # w+iv is the exponent of x in exp(-pi n^2 x) x^(w+iv).
    # All cells have length 1/4, centered at c, half-width 1/8.
    total=_point(g,0,0)
    zero=total
    K=max(0,w.__ceil__())
    if K>=3:
        raise ValueError("tail majorant requires real exponent <=2")
    for j in range(4*(T-1)):
        c=Q(9+2*j,8)
        L=_log(g,c)
        phase=g.scale_by(L,v)
        sine,cosine=g.trig(phase)
        xpower=g.exp(g.scale_by(L,w))
        for n in range(1,N+1):
            lam=g.scale_by(pi,n*n)
            factor=g.mul(xpower,g.exp(g.scale_by(lam,-c)))
            base=(g.mul(factor,cosine),g.mul(factor,sine))
            a,prev=_point(g,1,0),zero
            poly=_scale(g,a,Q(1,4))
            for k in range(degree):
                z=(g.sub(g.box(w-k),g.scale_by(lam,c)),g.box(v))
                nxt=_scale(g,_add(g,_mul(g,z,a),
                                    tuple(g.neg(g.mul(lam,x)) for x in prev)),1/(c*(k+1)))
                prev,a=a,nxt
                m=k+1
                if m%2==0:
                    poly=_add(g,poly,_scale(g,a,2*Q(1,8)**(m+1)/(m+1)))
            piece=_mul(g,base,poly)
            # Cauchy bound for the full analytic integrand on |z-c|=1/2.
            R=Q(1,2)
            M=max(Q(1),(c+R)**max(0,w.__ceil__()),
                        (c-R)**(-max(0,(-w).__ceil__())))
            exponent=-pi[0]*n*n*(c-R)+abs(v)*R/(c-R)
            M*=g.exp(g.box(exponent))[1]
            error=Q(1,4)*M*Q(1,4)**(degree+1)/Q(3,4)
            total=_add(g,total,tuple(g.widen(x,error) for x in piece))
    # x^w <= exp(K*(x-1)) <= exp(K*x) for x>=1.
    # All n>=1: n^2 >= 1+3(n-1), pi>3.
    outer=Q(10,9)*g.exp(g.box(-(3-K)*T))[1]/(3-K)
    # All n>N, x>=1: geometric ratio <= exp(-3*(2N+3)).
    D=3*(N+1)**2
    B=3*(2*N+3)
    omitted=(1+Q(1,B))*g.exp(g.box(-(D-K)))[1]/(D-K)
    tail=outer+omitted
    return tuple(g.widen(x,tail) for x in total),tail


def xi(sigma,t,terms=2,end=8,degree=20,bits=80):
    """xi(s)=1/2+s(s-1)/2 * integral_1^infty
    sum_{n>=1} exp(-pi*n^2*x) [x^(s/2-1)+x^((1-s)/2-1)] dx.
    Supported computational window -3<=Re(s)<=4, |Im(s)|<=32.
    The identity itself defines an entire function.
    """
    s,t=map(rational,(sigma,t))
    if not -3<=s<=4 or abs(t)>32:
        raise ValueError("supported xi window is -3..4 real, -32..32 imaginary")
    if type(terms) is not int or not 1<=terms<=8 or type(end) is not int or not 2<=end<=32:
        raise ValueError("terms 1..8 and integral endpoint 2..32 required")
    if type(degree) is not int or not 4<=degree<=48 or type(bits) is not int or not 24<=bits<=256:
        raise ValueError("Taylor degree 4..48 and precision 24..256 required")
    g=Grid(bits)
    pi=_pi(g)
    if pi[0]<=3:
        raise ArithmeticError("pi lower bound failed")
    A,ea=_integral(g,s/2-1,t/2,pi,terms,end,degree)
    if s==Q(1,2):
        # Integrands conjugate on the critical line, exactly real sum.
        I=(g.scale_by(A[0],2),g.box(0))
        eb=ea
    else:
        B,eb=_integral(g,(1-s)/2-1,-t/2,pi,terms,end,degree)
        I=_add(g,A,B)
    factor=_scale(g,_mul(g,_point(g,s,t),_point(g,s-1,t)),Q(1,2))
    result=_add(g,_point(g,Q(1,2),0),_mul(g,factor,I))
    if s==Q(1,2) or t==0:
        result=(result[0],g.box(0))
    return {"schema":"completed-xi-mellin/v1","sigma":pack(s),"t":pack(t),
            "terms":terms,"end":end,"degree":degree,"bits":bits,
            "integral_box":pack_box(I),"infinite_tail_upper":pack(ea+eb),
            "xi_box":pack_box(result),"scope":"classical theta Mellin identity; rigorous point enclosure"}


def verify_xi(sigma,t,terms,end,degree,bits,c):
    try:
        return _same(c,xi(sigma,t,terms,end,degree,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def symmetry(sigma,t,terms=2,end=8,degree=20,bits=80):
    s,t=map(rational,(sigma,t))
    A=xi(s,t,terms,end,degree,bits)
    B=xi(1-s,-t,terms,end,degree,bits)
    from mathos.research.analytic_intervals import unpack
    overlap=[]
    for a,b in zip(A["xi_box"],B["xi_box"]):
        lo=max(unpack(a[0]),unpack(b[0]))
        hi=min(unpack(a[1]),unpack(b[1]))
        if lo>hi:
            raise ArithmeticError("functional symmetry enclosures disjoint")
        overlap.append([pack(lo),pack(hi)])
    return {"schema":"xi-functional-symmetry/v1","direct":A,"reflected":B,
            "intersection":overlap,"scope":"analytic symmetry follows from the integral, not interval overlap"}


def verify_symmetry(sigma,t,terms,end,degree,bits,c):
    try:
        return _same(c,symmetry(sigma,t,terms,end,degree,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def critical_sign_change(left,right,terms=2,end=8,degree=20,bits=80):
    a,b=map(rational,(left,right))
    if not 0<a<b<=32:
        raise ValueError("ordered positive ordinates <=32 required")
    from mathos.research.analytic_intervals import unpack
    A=xi(Q(1,2),a,terms,end,degree,bits)
    B=xi(Q(1,2),b,terms,end,degree,bits)
    def sign(c):
        lo,hi=map(unpack,c["xi_box"][0])
        return 1 if lo>0 else -1 if hi<0 else 0
    x,y=sign(A),sign(B)
    return {"schema":"actual-critical-line-sign-change/v1","left":A,"right":B,
            "signs":[x,y],"status":"at_least_one_critical_line_zero" if x*y==-1 else "inconclusive",
            "uniqueness_certified":False,"global_zero_count_certified":False}


def verify_sign_change(left,right,terms,end,degree,bits,c):
    try:
        return _same(c,critical_sign_change(left,right,terms,end,degree,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
