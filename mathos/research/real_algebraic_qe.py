"""Exact univariate real quantifier elimination over rational coefficients.

Sturm isolation and sign-invariant cells decide parameter-free formulas
in one real variable, including algebraic-only counterexamples.
No floating point, degree ceiling or precision cap is used.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack,unpack


def read(rows):
    if type(rows) is not list:
        raise ValueError("polynomial term list required")
    out={}
    seen=set()
    for row in rows:
        if type(row) is not dict or set(row)!={"powers","coefficient"}:
            raise ValueError("invalid term")
        k=row["powers"]
        if type(k) is not list or len(k)!=1 or type(k[0]) is not int or k[0]<0 or k[0] in seen:
            raise ValueError("distinct natural univariate exponents required")
        seen.add(k[0])
        a=rational(row["coefficient"])
        if a:
            out[k[0]]=a
    return out


def rows(f,packed=False):
    return [{"powers":[k],"coefficient":pack(a) if packed else str(a)}
            for k,a in sorted(f.items()) if a]


def _add(f,g):
    h=f.copy()
    for k,a in g.items():
        h[k]=h.get(k,Q(0))+a
        if not h[k]:
            del h[k]
    return h


def _scale(f,a):
    return {k:a*b for k,b in f.items() if a*b}


def _mul(f,g):
    h={}
    for k,a in f.items():
        for j,b in g.items():
            h[k+j]=h.get(k+j,Q(0))+a*b
    return {k:a for k,a in h.items() if a}


def _divrem(f,g):
    if not g:
        raise ZeroDivisionError("zero polynomial")
    r=f.copy()
    q={}
    d=max(g)
    while r and max(r)>=d:
        k=max(r)-d
        a=r[k+d]/g[d]
        q[k]=a
        r=_add(r,{j+k:-a*b for j,b in g.items()})
    return q,r


def _exact_div(f,g):
    q,r=_divrem(f,g)
    if r:
        raise ArithmeticError("nonexact polynomial division")
    return q


def _monic(f):
    return _scale(f,1/f[max(f)]) if f else {}


def _derivative(f):
    return {k-1:k*a for k,a in f.items() if k}


def _gcd(f,g):
    while g:
        f,g=g,_divrem(f,g)[1]
    return _monic(f)


def _squarefree(f):
    return _monic(_exact_div(f,_gcd(f,_derivative(f)))) if f else {}


def _eval(f,x):
    return sum((a*x**k for k,a in f.items()),Q(0))


def _sign(x):
    return (x>0)-(x<0)


def _sturm(f):
    """Sturm chain for a nonzero squarefree polynomial; positive rescaling only."""
    if not f:
        raise ValueError("zero polynomial has infinitely many roots")
    f=_monic(f)
    g=_derivative(f)
    chain=[f]
    if g:
        chain.append(g)
    while g:
        r=_scale(_divrem(f,g)[1],-1)
        if not r:
            break
        r=_scale(r,1/abs(r[max(r)]))
        chain.append(r)
        f,g=g,r
    return chain


def _variation(chain,x):
    signs=[_sign(_eval(f,x)) for f in chain]
    nz=[s for s in signs if s]
    return sum(a!=b for a,b in zip(nz,nz[1:]))


def _count(chain,a,b):
    if not a<b or not _eval(chain[0],a) or not _eval(chain[0],b):
        raise ValueError("ordered nonroot interval endpoints required")
    n=_variation(chain,a)-_variation(chain,b)
    if n<0:
        raise ArithmeticError("invalid Sturm count")
    return n


def _bound(f):
    d=max(f)
    return Q(2)+max((abs(a/f[d]) for k,a in f.items() if k<d),default=Q(0))


def _union(fs):
    u={0:Q(1)}
    for f in fs:
        if f:
            g=_squarefree(f)
            u=_monic(_mul(u,_exact_div(g,_gcd(u,g))))
    return u


def _bits(bits):
    if type(bits) is not int or bits<1:
        raise ValueError("positive integer precision required")


def _isolate(u,bits):
    _bits(bits)
    chain=_sturm(u)
    B=_bound(u)
    eps=Q(1,1<<bits)
    pending=[(-B,B,_count(chain,-B,B))]
    out=[]
    while pending:
        a,b,n=pending.pop()
        if not n:
            continue
        if n==1 and b-a<=eps:
            out.append((a,b))
            continue
        # If a rational midpoint is a root, move toward the left
        # endpoint until a nonroot is found. Keep the split in the
        # central half by using distinct points approaching the midpoint.
        m=(a+b)/2
        step=(b-a)/4
        while not _eval(u,m):
            m=(a+b)/2-step
            step/=2
        left=_count(chain,a,m)
        right=_count(chain,m,b)
        if left+right!=n:
            raise ArithmeticError("root count not conserved")
        pending.append((m,b,right))
        pending.append((a,m,left))
    return out


def _check_intervals(u,intervals,bits):
    _bits(bits)
    chain=_sturm(u)
    B=_bound(u)
    eps=Q(1,1<<bits)
    if len(intervals)!=_count(chain,-B,B):
        raise ValueError("incomplete real root cover")
    previous=-B
    for a,b in intervals:
        if not previous<=a<b<=B or b-a>eps or _count(chain,a,b)!=1:
            raise ValueError("invalid isolating interval")
        previous=b
    return chain


def _root_sign(f,u,a,b):
    if not f:
        return 0
    common=_gcd(u,f)
    if _count(_sturm(common),a,b):
        return 0
    # All roots of f lie among roots of u. The unique root in
    # (a,b) is not a root of f, so f has constant sign there.
    return _sign(_eval(f,a))


def _cells(fs,u,intervals):
    if not intervals:
        return [{"kind":"interval","sample":pack(Q(0)),"signs":[_sign(_eval(f,Q(0))) for f in fs]}]
    cells=[]
    # Each isolated union root belongs to a factor iff that factor has a
    # root in its interval. Cache squarefree Sturm chains per fiber instead
    # of recomputing gcd(union,factor) for every root and every factor.
    chains=[_sturm(_squarefree(f)) if f and max(f)>0 else None for f in fs]
    def sign_at_root(f,chain,left,right):
        if not f:
            return 0
        if chain is not None and _count(chain,left,right):
            return 0
        return _sign(_eval(f,left))
    def open_cell(x):
        cells.append({"kind":"interval","sample":pack(x),"signs":[_sign(_eval(f,x)) for f in fs]})
    open_cell(intervals[0][0]-1)
    for i,(a,b) in enumerate(intervals):
        cells.append({"kind":"root","index":i,"interval":[pack(a),pack(b)],
                      "signs":[sign_at_root(f,chain,a,b) for f,chain in zip(fs,chains)]})
        if i+1<len(intervals):
            open_cell((b+intervals[i+1][0])/2)
        else:
            open_cell(b+1)
    return cells


def _formula(formula,m):
    """DNF: list of conjunctions, each atom [polynomial index, relation]."""
    if type(formula) is not list:
        raise ValueError("DNF list required")
    for clause in formula:
        if type(clause) is not list:
            raise ValueError("conjunction list required")
        for atom in clause:
            if (type(atom) is not list or len(atom)!=2 or type(atom[0]) is not int
                    or not 0<=atom[0]<m or atom[1] not in ("<","<=","=", "!=",">=",">")):
                raise ValueError("invalid sign atom")


def _truth(signs,formula):
    allowed={"<":(-1,),"<=":(-1,0),"=":(0,),"!=":(-1,1),">=":(0,1),">":(1,)}
    return any(all(signs[i] in allowed[r] for i,r in c) for c in formula)


def _build(fs,formula,quantifier,bits,intervals):
    _formula(formula,len(fs))
    if quantifier not in ("exists","forall"):
        raise ValueError("one existential or universal real quantifier required")
    u=_union(fs)
    chain=_check_intervals(u,intervals,bits)
    cells=_cells(fs,u,intervals)
    for cell in cells:
        cell["truth"]=_truth(cell["signs"],formula)
    truth=(any(c["truth"] for c in cells) if quantifier=="exists"
           else all(c["truth"] for c in cells))
    # Existential witnesses and universal counterexamples can be
    # algebraic root cells, not necessarily rational points.
    witness=next((i for i,c in enumerate(cells) if c["truth"]==(quantifier=="exists")),None)
    return {"version":"univariate-real-qe/v1","polynomials":[rows(f,True) for f in fs],
            "formula":[[a[:] for a in c] for c in formula],"quantifier":quantifier,
            "bits":bits,"defining_polynomial":rows(u,True),
            "sturm_chain":[rows(f,True) for f in chain],
            "isolating_intervals":[[pack(a),pack(b)] for a,b in intervals],
            "cells":cells,"truth":truth,"witness_cell":witness,
            "scope":"parameter_free_single_real_variable"}


def decide(polynomials,formula,quantifier="exists",bits=16):
    if type(polynomials) is not list:
        raise ValueError("polynomial list required")
    fs=[read(f) for f in polynomials]
    _formula(formula,len(fs))
    return _build(fs,formula,quantifier,bits,_isolate(_union(fs),bits))


def verify(polynomials,formula,quantifier,bits,c):
    """Replay the supplied root cover and sign cells; no isolation search."""
    try:
        if type(polynomials) is not list or type(c) is not dict:
            return False
        intervals=[]
        for row in c["isolating_intervals"]:
            if type(row) is not list or len(row)!=2:
                return False
            intervals.append(tuple(map(unpack,row)))
        return c==_build([read(f) for f in polynomials],formula,quantifier,bits,intervals)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError):
        return False


def nonnegative_on_set(inequalities,equalities,target,bits=16):
    """Decide a univariate closed semialgebraic implication exactly."""
    if type(inequalities) is not list or type(equalities) is not list:
        raise ValueError("constraint lists required")
    fs=inequalities+equalities+[target]
    # A counterexample satisfies every constraint and has negative target.
    atoms=[[i,">="] for i in range(len(inequalities))]
    atoms += [[i,"="] for i in range(len(inequalities),len(fs)-1)]
    atoms += [[len(fs)-1,"<"]]
    c=decide(fs,[atoms],"exists",bits)
    return {"version":"univariate-nonnegativity/v1","counterexample_search":c,
            "status":"counterexample" if c["truth"] else "nonnegative_on_set"}


def verify_nonnegative(inequalities,equalities,target,bits,c):
    try:
        fs=inequalities+equalities+[target]
        atoms=[[i,">="] for i in range(len(inequalities))]
        atoms += [[i,"="] for i in range(len(inequalities),len(fs)-1)]
        atoms += [[len(fs)-1,"<"]]
        q=c["counterexample_search"]
        return (verify(fs,[atoms],"exists",bits,q) and
                c=={"version":"univariate-nonnegativity/v1","counterexample_search":q,
                    "status":"counterexample" if q["truth"] else "nonnegative_on_set"})
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
