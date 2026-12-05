"""Local actual xi zero isolation by Rouche's theorem.

Use the completed-xi point enclosures, a real finite difference on the
critical line, and an analytic second-derivative bound on 0<=Re(s)<=1,
|Im(s)|<=16. No assumption of RH or preselected root multiplicity.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack,unpack
from mathos.research.polynomial_forms import _same
from mathos.research import completed_xi as cx


def isolate(center,radius,step="1/100000",terms=3,end=12,degree=24,bits=80):
    """A disk centered on the critical line, contained in the window.
    If |xi(c)|+r^2/2 < r * lower(|xi'(c)|), Rouche gives exactly one
    zero counted with multiplicity. Functional reflection + conjugation
    fixes that unique zero, placing it on the critical line.
    """
    t,r,h=map(rational,(center,radius,step))
    if r<=0 or h<=0 or r>Q(1,2) or t-r<=0 or t+max(h,r)>16:
        raise ValueError("positive disk and difference step in the supported strip required")
    A=cx.xi(Q(1,2),t,terms,end,degree,bits)
    B=cx.xi(Q(1,2),t+h,terms,end,degree,bits)
    g=Grid(bits)
    a,b=[tuple(map(unpack,c["xi_box"][0])) for c in (A,B)]
    derivative=g.widen(g.scale_by(g.sub(b,a),1/h),h/2)
    lower=max(Q(0),derivative[0],-derivative[1])
    value=max(map(abs,a))
    error=value+r*r/2
    ok=error<r*lower
    return {"schema":"xi-local-rouche/v1","center_ordinate":pack(t),"radius":pack(r),
            "difference_step":pack(h),"center_value":A,"shifted_value":B,
            "second_derivative_upper":pack(1),"real_derivative_interval":list(map(pack,derivative)),
            "linear_boundary_lower":pack(r*lower),"remainder_upper":pack(error),
            "status":"unique_simple_critical_line_zero" if ok else "inconclusive",
            "zero_count":1 if ok else None,
            "ordinate_interval":list(map(pack,(t-r,t+r))) if ok else None,
            "global_census_verified":False}


def verify_isolation(center,radius,step,terms,end,degree,bits,c):
    try:
        return _same(c,isolate(center,radius,step,terms,end,degree,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def census(bounds,intervals,terms=32,bits=48,max_depth=8,xi_terms=3,end=12,degree=24,xi_bits=80):
    """Compare disjoint local disks with an independently computed count.
    No user-supplied zero count or assumed uniqueness is accepted.
    All disk closures must lie strictly inside the contour.
    """
    from mathos.research import zeta_winding as zw
    from mathos.research.zeta_rectangles import _rectangle
    a,b,c,d=_rectangle(bounds)
    if type(intervals) is not list or len(intervals)>32:
        raise ValueError("at most 32 isolation pairs required")
    disks=[]
    previous=None
    for row in intervals:
        if type(row) is not list or len(row)!=2:
            raise ValueError("expected [center,radius]")
        t,r=map(rational,row)
        if r<=0 or not a<Q(1,2)-r<Q(1,2)+r<b or not c<t-r<t+r<d:
            raise ValueError("disk must be strictly inside contour")
        if previous is not None and t-r<=previous:
            raise ValueError("ordered disjoint disks required")
        previous=t+r
        disks.append(isolate(t,r,"1/100000",xi_terms,end,degree,xi_bits))
    count=zw.count(bounds,terms,bits,max_depth)
    n=sum(x["zero_count"]==1 for x in disks)
    total=count["zero_count"]
    if total is not None and n>total:
        raise ArithmeticError("local counts exceed contour count")
    return {"schema":"xi-bounded-census-comparison/v1","isolations":disks,
            "contour":count,"isolated_simple_zeros":n,
            "unaccounted_multiplicity":None if total is None else total-n,
            "all_zeros_in_contour_on_line":total is not None and total==n,
            "global_rh_certified":False}


def verify_census(bounds,intervals,terms,bits,max_depth,xi_terms,end,degree,xi_bits,c):
    try:
        return _same(c,census(bounds,intervals,terms,bits,max_depth,xi_terms,end,degree,xi_bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
