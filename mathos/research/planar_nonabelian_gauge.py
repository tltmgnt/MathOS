"""Open planar SU(2)/SU(3) lattice measures and compact-group transfer models.

The density is a product of positive central plaquette weights relative
to normalized link Haar measure. Planar rectangular loops admit an
exact character area law. The separate compact-group Markov transfer
model is not the physical four-dimensional Yang-Mills transfer matrix.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same
from mathos.research import compact_haar_characters as hc
from mathos.research import rational_cohomology as rc
from mathos.research.operator_states import _psd


def _shape(shape):
    if type(shape) is not list or len(shape)!=2 or any(type(x) is not int or x<1 for x in shape):
        raise ValueError("positive open rectangular plaquette shape required")
    return shape


def measure(n,shape,rows):
    w,h=_shape(shape)
    d=hc.density(n,rows)
    vertices=(w+1)*(h+1)
    edges=w*(h+1)+h*(w+1)
    if edges-vertices+1!=w*h:
        raise ArithmeticError("tree count mismatch")
    return {"schema":"planar-compact-gauge/v1","group":n,"shape":shape[:],
            "vertices":vertices,"edges":edges,"plaquettes":w*h,
            "tree_edges":vertices-1,"plaquette_density":d,
            "normalized_haar_partition":pack(1),
            "scope":"open planar lattice, independent plaquette Haar coordinates in axial tree gauge"}


def verify_measure(n,shape,rows,c):
    try:
        return _same(c,measure(n,shape,rows))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def rectangle(n,shape,rows,box,label):
    """box=[x0,y0,x1,y1], integer plaquette boundaries, positive area.
    For the normalized character of its oriented boundary,
    E[chi_pi(W)/d_pi]=(a_pi/d_pi)^area, with coefficient zero
    for absent nontrivial irreducibles and one for the trivial irrep.
    """
    w,h=_shape(shape)
    a,_=hc._density(n,rows)
    k=hc._label(n,label)
    if (type(box) is not list or len(box)!=4 or any(type(x) is not int for x in box)
            or not 0<=box[0]<box[2]<=w or not 0<=box[1]<box[3]<=h):
        raise ValueError("positive rectangle inside lattice required")
    area=(box[2]-box[0])*(box[3]-box[1])
    trivial=0 if n==2 else (0,0)
    r=Fraction(1) if k==trivial else a.get(k,Fraction(0))/hc._dim(n,k)
    return {"schema":"planar-nonabelian-wilson/v1","measure":measure(n,shape,rows),
            "rectangle":box[:],"label":label,"area":area,
            "perimeter":2*(box[2]-box[0]+box[3]-box[1]),
            "character_dimension":hc._dim(n,k),"per_plaquette_rate":pack(r),
            "normalized_character_expectation":pack(r**area)}


def verify_rectangle(n,shape,rows,box,label,c):
    try:
        return _same(c,rectangle(n,shape,rows,box,label))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def block(n,rows,side):
    if type(side) is not int or side<1:
        raise ValueError("positive block side required")
    return {"schema":"planar-character-block/v1","side":side,
            "convolution":hc.convolution(n,rows,side*side)}


def verify_block(n,rows,side,c):
    try:
        return _same(c,block(n,rows,side))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def transfer(n,rows,time_step):
    """Central convolution on L2(Haar), diagonal by Peter-Weyl.
    Zero eigenvalues are removed in the positive-time reconstructed
    nonnull sector (logarithm is not defined on the full kernel).
    """
    a,B=hc._density(n,rows)
    h=rational(time_step)
    if h<=0:
        raise ValueError("positive time step required")
    rho=max((v/hc._dim(n,k) for k,v in a.items()),default=Fraction(0))
    return {"schema":"central-markov-transfer/v1","density":hc.density(n,rows),
            "time_step":pack(h),"vacuum_multiplicity":1,
            "nonnull_dimension":1+sum(hc._dim(n,k)**2 for k in a),
            "excited_transfer_upper":pack(rho),
            "positive_sector_gap_lower":pack((1-rho)/h) if a else None,
            "kernel_present":True,"physical_gauge_gap_certified":False}


def verify_transfer(n,rows,time_step,c):
    try:
        return _same(c,transfer(n,rows,time_step))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def reflection(n,rows,time_step,insertions):
    """Exact reflected Gram on real character combinations.

    Each insertion [time, [[label, coefficient], ...]] represents a
    real combination of characters, with conjugate labels paired.
    Kij = <f_i,T^(ti+tj) f_j> in Haar L2. Orthogonality computes it.
    """
    a,_=hc._density(n,rows)
    model=transfer(n,rows,time_step)
    trivial=0 if n==2 else (0,0)
    rates={k:v/hc._dim(n,k) for k,v in a.items()}
    rates[trivial]=Fraction(1)
    if type(insertions) is not list:
        raise ValueError("insertion list required")
    data=[]
    for row in insertions:
        if type(row) is not list or len(row)!=2 or type(row[0]) is not int or row[0]<1 or type(row[1]) is not list:
            raise ValueError("strictly positive integer time and character terms required")
        f={}
        for term in row[1]:
            if type(term) is not list or len(term)!=2:
                raise ValueError("invalid character term")
            k=hc._label(n,term[0])
            if k in f:
                raise ValueError("duplicate character")
            f[k]=rational(term[1])
        if any(f.get(hc._dual(n,k),0)!=v for k,v in f.items()):
            raise ValueError("real conjugate-symmetric observables required")
        data.append((row[0],f))
    m=len(data)
    G=rc.matrix(m,m,[[sum((v*g.get(k,0)*rates.get(k,Fraction(0))**(t+s)
                             for k,v in f.items()),Fraction(0))
                      for s,g in data] for t,f in data])
    R,pivots,_=rc._reduce(G)
    return {"schema":"compact-character-reflection/v1","model":model,
            "insertions":[[t,[[k if n==2 else list(k),pack(v)] for k,v in sorted(f.items())]]
                          for t,f in data],
            "gram":rc._packed(G),"psd":_psd(G),
            "quotient_dimension":len(pivots),"nullspace":rc._packed(rc._kernel(R,pivots))}


def verify_reflection(n,rows,time_step,insertions,c):
    try:
        return _same(c,reflection(n,rows,time_step,insertions))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def correlation(n,rows,label,steps):
    """Connected stationary Haar Markov character correlation
    E[conj(chi_pi(X0))*chi_pi(X_steps)] minus mean product.
    The unnormalized irreducible character has Haar L2 norm one.
    """
    a,_=hc._density(n,rows)
    k=hc._label(n,label)
    if type(steps) is not int or steps<0:
        raise ValueError("nonnegative integer time required")
    trivial=0 if n==2 else (0,0)
    rho=max((v/hc._dim(n,j) for j,v in a.items()),default=Fraction(0))
    val=Fraction(0) if k==trivial else (a.get(k,Fraction(0))/hc._dim(n,k))**steps
    return {"schema":"compact-character-correlation/v1","density":hc.density(n,rows),
            "label":label,"steps":steps,"connected":pack(val),"upper":pack(rho**steps),
            "scope":"stationary compact-group Markov chain, not four-dimensional gauge correlation"}


def verify_correlation(n,rows,label,steps,c):
    try:
        return _same(c,correlation(n,rows,label,steps))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def scaling_obstruction(n,rows,label,cell_area,physical_area):
    """For this fixed positive-character density regime, shrinking cells
    at fixed positive area cannot give a nonzero finite-tension area law.
    The uniform envelope bounds a nontrivial sector by B/dim^2.
    The rational string-tension lower bound uses -log(r)>=1-r.
    """
    a,B=hc._density(n,rows)
    k=hc._label(n,label)
    if k==(0 if n==2 else (0,0)):
        raise ValueError("nontrivial representation required")
    h,A=map(rational,(cell_area,physical_area))
    if h<=0 or A<=0 or (A/h).denominator!=1:
        raise ValueError("positive physical area containing integer cells required")
    d=hc._dim(n,k)
    r=a.get(k,Fraction(0))/d
    upper=B/(d*d)
    N=int(A/h)
    return {"schema":"planar-strong-coupling-scaling-obstruction/v1",
            "density":hc.density(n,rows),"label":label,
            "cell_area":pack(h),"physical_area":pack(A),"cells":N,
            "rate_upper":pack(upper),"wilson_expectation":pack(r**N),
            "uniform_wilson_upper":pack(upper**N),
            "tension_lower":pack((1-upper)/h),
            "scope":"uniform envelope B<1 in this restricted character family",
            "continuum_mass_gap_certified":False}


def verify_scaling(n,rows,label,cell_area,physical_area,c):
    try:
        return _same(c,scaling_obstruction(n,rows,label,cell_area,physical_area))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
