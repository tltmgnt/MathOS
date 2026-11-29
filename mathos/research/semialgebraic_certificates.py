"""Exact rational preordering/ideal certificates and fair degree search.

The closed basic semialgebraic set is g_i>=0, h_j=0. Proofs are
coefficient identities with PSD Gram blocks, never numerical SDP claims.
"""
from fractions import Fraction as Q
from itertools import combinations, combinations_with_replacement, count, product
from mathos.research.analytic_intervals import rational,pack
from mathos.research import navier_stokes_polynomial_lyapunov as p
from mathos.research import navier_stokes_lyapunov as ly


def _problem(n,inequalities,equalities,target):
    if type(n) is not int or n<0 or type(inequalities) is not list or type(equalities) is not list:
        raise ValueError("invalid constraint system")
    return [p.read(f,n) for f in inequalities],[p.read(f,n) for f in equalities],p.read(target,n)


def _factor(g,indices,n):
    if (type(indices) is not list or any(type(i) is not int or not 0<=i<len(g) for i in indices)
            or indices!=sorted(set(indices))):
        raise ValueError("sorted distinct constraint indices required")
    f={(0,)*n:Q(1)}
    for i in indices:
        f=p.mul(f,g[i])
    return f


def _keys(keys,n):
    if type(keys) is not list:
        raise ValueError("monomial list required")
    z=[p._key(k,n) for k in keys]
    if len(set(z))!=len(z):
        raise ValueError("duplicate monomial")
    return z


def _shift(f,k):
    return {tuple(a+b for a,b in zip(j,k)):v for j,v in f.items()}


def certificate(n,inequalities,equalities,target,blocks,multipliers):
    """target = sum_S (z_S^T G_S z_S) prod_{i in S} g_i + sum_j q_j h_j."""
    g,h,f=_problem(n,inequalities,equalities,target)
    if type(blocks) is not list or type(multipliers) is not list or len(multipliers)!=len(h):
        raise ValueError("invalid certificate shape")
    rhs={}
    records=[]
    valid=True
    for b in blocks:
        if type(b) is not dict or set(b)!={"constraints","monomials","gram"}:
            raise ValueError("invalid Gram block")
        factor=_factor(g,b["constraints"],n)
        z=_keys(b["monomials"],n)
        m=len(z)
        A=b["gram"]
        if type(A) is not list or len(A)!=m or any(type(r) is not list or len(r)!=m for r in A):
            raise ValueError("invalid Gram shape")
        A=[[rational(a) for a in row] for row in A]
        if any(A[i][j]!=A[j][i] for i in range(m) for j in range(m)):
            raise ValueError("symmetric Gram required")
        block=p.add(*({tuple(x+y for x,y in zip(z[i],z[j])):A[i][j]}
                      for i in range(m) for j in range(m) if A[i][j]))
        ldl=ly._psd(A)
        valid=valid and ldl is not None
        rhs=p.add(rhs,p.mul(block,factor))
        records.append({"constraints":b["constraints"][:],"monomials":[list(k) for k in z],
                        "gram":[[str(a) for a in row] for row in A],"ldl":ldl})
    q=[p.read(x,n) for x in multipliers]
    rhs=p.add(rhs,*(p.mul(a,b) for a,b in zip(q,h)))
    residual=p.add(f,p.scale(rhs,-1))
    ok=valid and not residual
    return {"version":"rational-preordering/v1","dimension":n,
            "inequalities":[p.rows(x,True) for x in g],"equalities":[p.rows(x,True) for x in h],
            "target":p.rows(f,True),"blocks":records,"multipliers":[p.rows(x) for x in q],
            "identity_residual":p.rows(residual,True),
            "status":("infeasible" if f=={(0,)*n:Q(-1)} else "nonnegative_on_set") if ok else "inconclusive"}


def verify(n,inequalities,equalities,target,blocks,multipliers,c):
    try:
        return c==certificate(n,inequalities,equalities,target,blocks,multipliers)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def point(n,inequalities,equalities,target,coordinates):
    g,h,f=_problem(n,inequalities,equalities,target)
    if type(coordinates) is not list or len(coordinates)!=n:
        raise ValueError("invalid point dimension")
    x=list(map(rational,coordinates))
    G=[p.evaluate(a,x) for a in g]
    H=[p.evaluate(a,x) for a in h]
    P=p.evaluate(f,x)
    feasible=all(a>=0 for a in G) and not any(H)
    return {"version":"semialgebraic-point/v1","coordinates":[pack(a) for a in x],
            "inequalities":[pack(a) for a in G],"equalities":[pack(a) for a in H],
            "target":pack(P),"status":"counterexample" if feasible and P<0 else
            "feasible_point" if feasible else "outside_set"}


def verify_point(n,inequalities,equalities,target,coordinates,c):
    try:
        return c==point(n,inequalities,equalities,target,coordinates)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def _affine(columns,target):
    keys=sorted(set(target).union(*(set(f) for f in columns)))
    m=len(columns)
    A=[[f.get(k,Q(0)) for f in columns]+[target.get(k,Q(0))] for k in keys]
    pivots=[]
    for j in range(m):
        i=len(pivots)
        r=next((r for r in range(i,len(A)) if A[r][j]),None)
        if r is None:
            continue
        A[i],A[r]=A[r],A[i]
        d=A[i][j]
        A[i]=[a/d for a in A[i]]
        for r in range(len(A)):
            if r!=i and A[r][j]:
                d=A[r][j]
                A[r]=[a-d*b for a,b in zip(A[r],A[i])]
        pivots.append(j)
    if any(not any(r[:-1]) and r[-1] for r in A):
        return None
    free=[j for j in range(m) if j not in pivots]
    def solve(values):
        x=[Q(0)]*m
        for j,a in zip(free,values):
            x[j]=a
        for i,j in enumerate(pivots):
            x[j]=A[i][-1]-sum((A[i][k]*x[k] for k in free),Q(0))
        return x
    return free,solve


def search(n,inequalities,equalities,target,templates,ideal_monomials):
    """Exact coefficient matching, then rational free-coordinate enumeration.

    Each template specifies a squarefree constraint product and a Gram
    monomial basis. Each equality has an unrestricted multiplier basis.
    """
    g,h,f=_problem(n,inequalities,equalities,target)
    if type(templates) is not list or type(ideal_monomials) is not list or len(ideal_monomials)!=len(h):
        raise ValueError("invalid search template")
    columns=[]
    blocks=[]
    for t in templates:
        if type(t) is not dict or set(t)!={"constraints","monomials"}:
            raise ValueError("invalid block template")
        factor=_factor(g,t["constraints"],n)
        z=_keys(t["monomials"],n)
        entries=[]
        for i,k in enumerate(z):
            for j in range(i,len(z)):
                s=tuple(a+b for a,b in zip(k,z[j]))
                entries.append((i,j,len(columns)))
                columns.append(p.scale(_shift(factor,s),1 if i==j else 2))
        blocks.append((t["constraints"][:],z,entries))
    ideals=[]
    for h_j,monomials in zip(h,ideal_monomials):
        entries=[]
        for k in _keys(monomials,n):
            entries.append((k,len(columns)))
            columns.append(_shift(h_j,k))
        ideals.append(entries)
    affine=_affine(columns,f)
    if affine is None:
        yield {"status":"coefficient_identity_impossible","scope":"specified_template_only"}
        return
    free,solve=affine
    def candidate(values):
        x=solve(values)
        b=[]
        for ids,z,entries in blocks:
            A=[[Q(0)]*len(z) for _ in z]
            for i,j,k in entries:
                A[i][j]=A[j][i]=x[k]
            b.append({"constraints":ids,"monomials":[list(k) for k in z],"gram":A})
        q=[p.rows({k:x[j] for k,j in entries if x[j]}) for entries in ideals]
        return certificate(n,inequalities,equalities,target,b,q)
    c=candidate([Q(0)]*len(free))
    done=c["status"]!="inconclusive"
    yield c
    if done or not free:
        return
    for height in count(1):
        for den in range(1,height+1):
            for nums in product(range(-height,height+1),repeat=len(free)):
                if not any(nums) or max([den]+[abs(a) for a in nums])!=height:
                    continue
                c=candidate([Q(a,den) for a in nums])
                done=c["status"]!="inconclusive"
                yield c
                if done:
                    return


def monomials(n,degree):
    if type(n) is not int or n<0 or type(degree) is not int or degree<0:
        raise ValueError("natural dimension and degree required")
    for d in range(degree+1):
        for indices in combinations_with_replacement(range(n),d):
            yield list(p._monomial(n,indices))


def hierarchy(n,inequalities,equalities,target):
    """Dovetail all degrees rather than wait forever on one Gram problem."""
    _problem(n,inequalities,equalities,target)
    active=[]
    for degree in count(0):
        z=list(monomials(n,degree))
        templates=[{"constraints":list(S),"monomials":z}
                   for k in range(len(inequalities)+1)
                   for S in combinations(range(len(inequalities)),k)]
        active.append((degree,search(n,inequalities,equalities,target,templates,
                                     [z for _ in equalities])))
        remaining=[]
        for d,it in active:
            c=next(it,None)
            if c is not None:
                done=c["status"] in ("nonnegative_on_set","infeasible")
                yield {"degree":d,"certificate":c}
                if done:
                    return
                remaining.append((d,it))
        active=remaining


def replay(n,inequalities,equalities,target,c):
    """Reconstruct a proof directly, without rerunning the discovery search."""
    try:
        b=[{k:r[k] for k in ("constraints","monomials","gram")} for r in c["blocks"]]
        return verify(n,inequalities,equalities,target,b,c["multipliers"],c)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def region_budget(basis,reference,viscosity,inequalities,equalities,barriers,
                  polynomial,positivity,decay,*,order=0,rate=1):
    """Use coupled polynomial constraints to certify a reference mass budget.

    barriers[i] contains a nonnegative scalar lambda and certificate
    for L_F g_i + lambda*g_i >=0 on the region. Equalities must be
    globally conserved. All certificates replay against derived targets.
    """
    closure,F,x,D,C=p._setup(basis,reference,viscosity,order)
    n=len(F)
    g,h,V=_problem(n,inequalities,equalities,polynomial)
    c=rational(rate)
    if c<=0 or type(barriers) is not list or len(barriers)!=len(g):
        raise ValueError("positive rate and one barrier per inequality required")
    def lie(f):
        return p.add(*(p.mul(p.derivative(f,i),a) for i,a in enumerate(F)))
    def check(target,w):
        if type(w) is not dict or set(w)!={"blocks","multipliers"}:
            raise ValueError("invalid proof witness")
        return certificate(n,inequalities,equalities,p.rows(target),w["blocks"],w["multipliers"])
    proofs=[]
    for a,b in zip(g,barriers):
        if type(b) is not dict or set(b)!={"lambda","proof"}:
            raise ValueError("invalid barrier")
        lam=rational(b["lambda"])
        if lam<0:
            raise ValueError("nonnegative barrier rate required")
        proofs.append({"lambda":pack(lam),"certificate":check(p.add(lie(a),p.scale(a,lam)),b["proof"])})
    equal_derivatives=[lie(a) for a in h]
    initial=point(n,inequalities,equalities,polynomial,x)
    pos=check(V,positivity)
    dec=check(p.add(p.scale(lie(V),-1),p.scale(p._quadratic(D),-c)),decay)
    # An infeasibility certificate for a derived target -1 is not
    # accepted here as a positive region proof.
    valid=(initial["status"]=="feasible_point" and not any(equal_derivatives)
           and all(a["certificate"]["status"]=="nonnegative_on_set" for a in proofs)
           and pos["status"]=="nonnegative_on_set" and dec["status"]=="nonnegative_on_set")
    return {"version":"ns-semialgebraic-region-budget/v1","closure":closure,"order":order,
            "rate":pack(c),"initial":initial,"barriers":proofs,
            "equality_lie_derivatives":[p.rows(a,True) for a in equal_derivatives],
            "positivity":pos,"decay":dec,
            "reference_integrated_Y0_squared_upper":pack(C*p.evaluate(V,x)/c) if valid else None,
            "status":"invariant_region_budget" if valid else "inconclusive",
            "scope":"finite_invariant_ODE_with_documented_coupled_barrier_argument"}


def verify_region(basis,reference,viscosity,inequalities,equalities,barriers,
                  polynomial,positivity,decay,c,**kwargs):
    try:
        return c==region_budget(basis,reference,viscosity,inequalities,equalities,barriers,
                                polynomial,positivity,decay,**kwargs)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def optimization_bound(n,inequalities,equalities,objective,lower,blocks,multipliers,coordinates=None):
    """Certified lower bound and optional feasible upper bound on an infimum."""
    _,_,f=_problem(n,inequalities,equalities,objective)
    L=rational(lower)
    target=p.add(f,{(0,)*n:-L})
    c=certificate(n,inequalities,equalities,p.rows(target),blocks,multipliers)
    w=None if coordinates is None else point(n,inequalities,equalities,objective,coordinates)
    U=None
    if w is not None and w["status"]!="outside_set":
        U=p.evaluate(f,list(map(rational,coordinates)))
    valid=c["status"]=="nonnegative_on_set"
    if valid and U is not None and U<L:
        raise ArithmeticError("inconsistent optimization bounds")
    return {"version":"semialgebraic-infimum-bound/v1","objective":p.rows(f,True),
            "proposed_lower":pack(L),"certificate":c,"point":w,
            "lower":pack(L) if valid else None,"upper":pack(U) if U is not None else None,
            "gap":pack(U-L) if valid and U is not None else None,
            "status":"optimal_value_attained" if valid and U==L else
                     "lower_bound_verified" if valid else "inconclusive"}


def verify_optimization(n,inequalities,equalities,objective,lower,blocks,multipliers,coordinates,c):
    try:
        return c==optimization_bound(n,inequalities,equalities,objective,lower,blocks,multipliers,coordinates)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
