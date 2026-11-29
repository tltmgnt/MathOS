"""Hodge class realization on powers of a square-lattice CM elliptic curve.

The exterior algebra is Betti cohomology in the dual integral cycle
basis. Divisors are pullbacks of the point class under projections
and the homomorphisms z_i+z_j, z_i+i*z_j. The classical elliptic
uniformization and Kunneth comparison are inputs.
"""
from fractions import Fraction as Q
from itertools import combinations
from mathos.research import rational_cohomology as rc
from mathos.research.derived_complexes import _rank,_join
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same
from mathos.research.congruent_lfunction import _data


def _wedge(a,b):
    out={}
    for u,c in a.items():
        for v,d in b.items():
            if set(u).intersection(v):
                continue
            m=tuple(sorted(u+v))
            s=(-1)**sum(i>j for i in u for j in v)
            out[m]=out.get(m,Q(0))+s*c*d
    return {m:c for m,c in out.items() if c}


def _record(a):
    return [[list(m),pack(c)] for m,c in sorted(a.items())]


def _divisors(g):
    rows=[]
    for i in range(g):
        rows.append((["projection",i],{(2*i,2*i+1):Q(1)}))
    for i,j in combinations(range(g),2):
        x,y=2*i,2*i+1
        u,v=2*j,2*j+1
        rows.append((["sum",i,j],_wedge({(x,):Q(1),(u,):Q(1)},{(y,):Q(1),(v,):Q(1)})))
        rows.append((["cm_sum",i,j],_wedge({(x,):Q(1),(v,):Q(-1)},{(y,):Q(1),(u,):Q(1)})))
    return rows


def realize(d,g,p,coefficients=None):
    _data(d)
    if type(g) is not int or not 1<=g<=3 or type(p) is not int or not 0<=p<=g:
        raise ValueError("1..3 elliptic factors and codimension 0..g required")
    bases=list(combinations(range(2*g),2*p))
    idx={m:i for i,m in enumerate(bases)}
    n=len(bases)
    J=rc.matrix(n,n,[[0]*n for _ in bases])
    # Derivation induced by the real complex structure on H^1:
    # J(x)=-y, J(y)=x. Eigenvalues on H^{a,b} are +/- i(a-b).
    for col,m in enumerate(bases):
        for k,i in enumerate(m):
            t=m[:k]+(i^1,)+m[k+1:]
            if len(set(t))!=len(t):
                continue
            s=(-1)**sum(t[a]>t[b] for a in range(len(t)) for b in range(a+1,len(t)))
            J["entries"][idx[tuple(sorted(t))]][col]+=s*(1 if i%2 else -1)
    K=rc._kernel(*rc._reduce(J)[:2])
    divs=_divisors(g)
    words=[((),{():Q(1)})]
    for k in range(p):
        level=list(combinations(range(2*g),2*(k+1)))
        products=[(word+(j,),_wedge(a,b)) for word,a in words for j,(_,b) in enumerate(divs)]
        M=rc.matrix(len(level),len(products),[[a.get(m,0) for _,a in products] for m in level])
        words=[products[j] for j in rc._reduce(M)[1]]
    M=rc.matrix(n,len(words),[[a.get(m,0) for _,a in words] for m in bases])
    if _rank(rc._mul(J,M)) or M["cols"]!=K["cols"]:
        raise ArithmeticError("divisor products do not span the Hodge kernel")
    coords=None
    if coefficients is not None:
        if type(coefficients) is not list or len(coefficients)!=n:
            raise ValueError("one rational coefficient per exterior basis monomial required")
        v=rc.matrix(n,1,[[rational(x)] for x in coefficients])
        if _rank(rc._mul(J,v)):
            raise ValueError("input is not a rational Hodge class")
        R,piv,_=rc._reduce(_join(M,v))
        if piv!=list(range(M["cols"])):
            raise ArithmeticError("cycle coordinates not resolved")
        coords=[R["entries"][i][-1] for i in range(M["cols"])]
        if rc._mul(M,rc.matrix(len(coords),1,[[c] for c in coords]))!=v:
            raise ArithmeticError("cycle reconstruction mismatch")
        coords=list(map(pack,coords))
    return {"schema":"cm-elliptic-power-cycle-realization/v1","d":d,"factors":g,
            "codimension":p,"exterior_basis":list(map(list,bases)),
            "hodge_kernel":rc._packed(K),"complex_structure_derivation":rc._packed(J),
            "divisors":[{"map":name,"class":_record(a)} for name,a in divs],
            "product_basis":[{"divisor_indices":list(w),"class":_record(a)} for w,a in words],
            "hodge_dimension":K["cols"],"cycle_span_dimension":M["cols"],
            "input_cycle_coordinates":coords,
            "scope":"powers of the same square-lattice CM elliptic curve, not general abelian varieties"}


def verify_realization(d,g,p,coefficients,c):
    try:
        return _same(c,realize(d,g,p,coefficients))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
