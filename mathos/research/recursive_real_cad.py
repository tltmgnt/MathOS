"""Recursive sign-invariant CAD for finite rational polynomial sentences.

Projection uses coefficients and symmetric Bezout rank indicators for
individual polynomials and pair products, including every possible
degree drop. Lifting uses nested ordered algebraic sample fields.
"""
from fractions import Fraction as Q
from itertools import combinations
from mathos.research import real_algebraic_qe as a
from mathos.research import bivariate_cad as b
from mathos.research import navier_stokes_polynomial_lyapunov as p
from mathos.research.analytic_intervals import pack,unpack


def _coefficients(f):
    out={}
    for k,z in f.items():
        out.setdefault(k[-1],{})[k[:-1]]=z
    return out


def _rank_indicators(f,n):
    """Characteristic coefficients of the symmetric Bezout matrix of f,f'.

    At a specialization with degree d, its rank is d-deg gcd(f,f').
    Characteristic coefficients of a real symmetric matrix determine rank.
    """
    d=max(f)
    if d<2:
        return []
    g={i-1:p.scale(v,i) for i,v in f.items() if i}
    A=[[{} for _ in range(d)] for _ in range(d)]
    for i in range(d+1):
        for j in range(i):
            z=p.add(p.mul(f.get(i,{}),g.get(j,{})),
                    p.scale(p.mul(f.get(j,{}),g.get(i,{})),-1))
            if z:
                for l in range(i-j):
                    r,s=i-1-l,j+l
                    A[r][s]=p.add(A[r][s],z)
    # Faddeev-LeVerrier, valid over the rational polynomial ring.
    one={(0,)*n:Q(1)}
    B=[[one if i==j else {} for j in range(d)] for i in range(d)]
    out=[]
    for k in range(1,d+1):
        C=[[p.add(*(p.mul(A[i][h],B[h][j]) for h in range(d)))
            for j in range(d)] for i in range(d)]
        c=p.scale(p.add(*(C[i][i] for i in range(d))),Q(-1,k))
        out.append(c)
        for i in range(d):
            C[i][i]=p.add(C[i][i],c)
        B=C
    if any(z for row in B for z in row):
        raise ArithmeticError("characteristic identity failed")
    return out


def _project(fs,n,*,legacy=False):
    """Projection robust to nullification on positive-dimensional cells."""
    unique={}
    def add(f):
        if f and any(any(k) for k in f):
            z=f[max(f)]
            f=p.scale(f,1/z)
            unique[tuple(sorted(f.items()))]=f
    active=[]
    for f in fs:
        if f:
            active.append(f)
    # Pair products track collisions between distinct input root sets.
    # Products with y-constant factors cannot add a root or collision.
    moving=[f for f in active if any(k[-1] for k in f)]
    # For affine fibers, individual coefficients determine degree drops
    # and the determinant of each pair determines equality of their roots.
    # Pair products and their quadratic Bezout indicators are redundant
    # in this case and can cause a combinatorial blow-up at lower levels.
    # Keep the old projection available for replay of existing certificates.
    affine=not legacy and all(max(k[-1] for k in f)==1 for f in moving)
    if affine:
        for f,g in combinations(moving,2):
            F,G=_coefficients(f),_coefficients(g)
            add(p.add(p.mul(F.get(1,{}),G.get(0,{})),
                      p.scale(p.mul(F.get(0,{}),G.get(1,{})),-1)))
    pairs=[] if affine else [p.mul(f,g) for f,g in combinations(moving,2)]
    for f in active+pairs:
        coeff=_coefficients(f)
        for q in coeff.values():
            add(q)
        for d in sorted(coeff):
            if d>=2:
                truncated={j:q for j,q in coeff.items() if j<=d}
                for q in _rank_indicators(truncated,n-1):
                    add(q)
    return [unique[k] for k in sorted(unique)]


class _Tower:
    """An ordered simple algebraic extension at one isolated real root.

    Coefficients may belong to an earlier extension. The defining
    polynomial need not be irreducible; zero tests use the selected root.
    """
    def __init__(self,u,l,r,depth):
        self.u,self.l,self.r,self.depth=u,l,r,depth
        self.chain=a._sturm(u)

    def sign(self,f):
        if not f:
            return 0
        if max(f)==0:
            return a._sign(f[0])
        common=a._gcd(self.u,f)
        if a._count(a._sturm(common),self.l,self.r):
            return 0
        chain=a._sturm(a._squarefree(f))
        while True:
            l,r=self.l,self.r
            if a._eval(f,l) and a._eval(f,r) and not a._count(chain,l,r):
                return a._sign(a._eval(f,l))
            m=b._split(self.u,l,r)
            if a._count(self.chain,l,m):
                self.r=m
            else:
                self.l=m

    def make(self,n,d=None):
        d={0:Q(1)} if d is None else d
        n=a._divrem(n,self.u)[1]
        d=a._divrem(d,self.u)[1]
        if not self.sign(d):
            raise ZeroDivisionError("denominator vanishes at selected root")
        if not self.sign(n):
            return Q(0)
        if max(d)==0:
            if max(n)==0:
                return n[0]/d[0]
            return _Value(self,a._scale(n,1/d[0]),{0:Q(1)})
        g=a._gcd(n,d)
        n,d=a._exact_div(n,g),a._exact_div(d,g)
        s=1/d[max(d)]
        return _Value(self,a._scale(n,s),a._scale(d,s))


class _Value:
    def __init__(self,field,n,d):
        self.field,self.n,self.d=field,n,d

    def _later(self,z):
        return isinstance(z,_Value) and z.field.depth>self.field.depth

    def _coerce(self,z):
        if isinstance(z,_Value):
            if z.field is self.field:
                return z
            if z.field.depth>=self.field.depth:
                raise ValueError("incompatible algebraic extensions")
        elif type(z) not in (int,Q):
            raise TypeError("exact coefficient required")
        else:
            z=Q(z)
        return _Value(self.field,{0:z} if z else {},{0:Q(1)})

    def __bool__(self):
        return bool(self.n)

    def __neg__(self):
        return _Value(self.field,a._scale(self.n,-1),self.d)

    def __add__(self,z):
        if self._later(z):
            return z.__radd__(self)
        z=self._coerce(z)
        return self.field.make(a._add(a._mul(self.n,z.d),a._mul(z.n,self.d)),a._mul(self.d,z.d))

    __radd__=__add__

    def __sub__(self,z):
        if self._later(z):
            return z.__rsub__(self)
        return self+-self._coerce(z)

    def __rsub__(self,z):
        return self._coerce(z)+-self

    def __mul__(self,z):
        if self._later(z):
            return z.__rmul__(self)
        z=self._coerce(z)
        return self.field.make(a._mul(self.n,z.n),a._mul(self.d,z.d))

    __rmul__=__mul__

    def __truediv__(self,z):
        if self._later(z):
            return z.__rtruediv__(self)
        z=self._coerce(z)
        return self.field.make(a._mul(self.n,z.d),a._mul(self.d,z.n))

    def __rtruediv__(self,z):
        return self._coerce(z)/self

    def __pow__(self,k):
        if type(k) is not int or k<0:
            raise ValueError("natural exponent required")
        result=Q(1)
        z=self
        while k:
            if k%2:
                result=result*z
            k//=2
            if k:
                z=z*z
        return result

    def _sign(self):
        return self.field.sign(self.n)*self.field.sign(self.d)

    def __lt__(self,z):
        if self._later(z):
            return z.__gt__(self)
        v=self-z
        return (v._sign() if isinstance(v,_Value) else a._sign(v))<0

    def __gt__(self,z):
        if self._later(z):
            return z.__lt__(self)
        v=self-z
        return (v._sign() if isinstance(v,_Value) else a._sign(v))>0

    def __abs__(self):
        return -self if self._sign()<0 else self


def _specialize(f,coordinates):
    out={}
    for k,z in f.items():
        for x,i in zip(coordinates,k[:-1]):
            if i:
                z=z*x**i
        j=k[-1]
        out[j]=out.get(j,Q(0))+z
    return {j:z for j,z in out.items() if z}


def _derivative_closure(fs,d):
    """Preserve input order and append all nonzero last-variable derivatives."""
    out=list(fs)
    seen={tuple(sorted(f.items())) for f in fs}
    for f in fs:
        while f:
            f=p.derivative(f,d-1)
            key=tuple(sorted(f.items()))
            if f and key not in seen:
                seen.add(key)
                out.append(f)
    return out


def _root_sample(fiber, signs, l, r, depth):
    """Use the smallest nonzero fiber factor vanishing at the isolated root.

    The union is squarefree and the interval contains exactly one union root,
    so any nonzero factor with sign zero selects the same root. A linear
    factor gives the root exactly in the existing coefficient field; no
    artificial algebraic extension is needed.
    """
    candidates=[f for f,sign in zip(fiber,signs) if f and sign==0]
    if not candidates:
        raise ArithmeticError("union root has no vanishing fiber factor")
    f=min(candidates,key=lambda g:max(g))
    if max(f)==1:
        value=-f.get(0,Q(0))/f[1]
        if not l<value<r:
            raise ArithmeticError("linear root outside isolated interval")
        return value
    field=_Tower(a._squarefree(f),l,r,depth)
    return field.make({1:Q(1)})


def _build(polynomials,formula,quantifiers,bits,provided=None,*,derivative_levels=0):
    if (type(quantifiers) is not list or not quantifiers or
            any(q not in ("exists","forall") for q in quantifiers) or type(polynomials) is not list):
        raise ValueError("nonempty ordered real quantifier list required")
    a._bits(bits)
    n=len(quantifiers)
    if type(derivative_levels) is not int or not 0<=derivative_levels<n:
        raise ValueError("derivative levels must be a proper initial segment")
    fs=[p.read(f,n) for f in polynomials]
    a._formula(formula,len(fs))
    levels=[fs]
    for d in range(n,1,-1):
        lower=_project(levels[-1],d)
        if d-1<=derivative_levels:
            lower=_derivative_closure(lower,d-1)
        if provided is not None:
            # Recompute either exact projection rule, never trust supplied
            # projection polynomials. This also supports old checkpoints.
            expected=provided["projection"][d-2]
            if [p.rows(f,True) for f in lower]!=expected:
                lower=_project(levels[-1],d,legacy=True)
                if d-1<=derivative_levels:
                    lower=_derivative_closure(lower,d-1)
                if [p.rows(f,True) for f in lower]!=expected:
                    raise ValueError("projection level mismatch")
        levels.append(lower)
    levels.reverse()
    # Flat stack table, indexed by paths of cell indices.
    # Iterative traversal avoids a recursion ceiling in CAD construction.
    supplied=None
    if provided is not None:
        supplied={}
        for s in provided["stacks"]:
            key=tuple(s["path"])
            if key in supplied:
                raise ValueError("duplicate stack path")
            supplied[key]=s
    todo=[((),())]
    stacks=[]
    by_path={}
    while todo:
        path,x=todo.pop()
        d=len(path)
        fiber=[_specialize(f,x) for f in levels[d]]
        u=a._union(fiber)
        B=b._fiber_bound(u)
        intervals=b._fiber_intervals(u,bits,B,None if supplied is None else
                                    b._decode_intervals(supplied[path]["intervals"]))
        cells=a._cells(fiber,u,intervals)
        stack={"path":list(path),"fiber_degrees":[max(f,default=-1) for f in fiber],
               "intervals":[[pack(l),pack(r)] for l,r in intervals],"cells":cells}
        stacks.append(stack)
        by_path[path]=stack
        children=[]
        for i,c in enumerate(cells):
            if d+1==n:
                c["truth"]=a._truth(c["signs"],formula)
            else:
                if c["kind"]=="root":
                    l,r=intervals[c["index"]]
                    value=_root_sample(fiber,c["signs"],l,r,d+1)
                else:
                    value=unpack(c["sample"])
                children.append((path+(i,),x+(value,)))
        todo.extend(reversed(children))
    if supplied is not None and set(supplied)!=set(by_path):
        raise ValueError("extra stack paths")
    for s in reversed(stacks):
        path=tuple(s["path"])
        if len(path)+1<n:
            for i,c in enumerate(s["cells"]):
                c["truth"]=by_path[path+(i,)]["truth"]
        s["truth"]=b._truth(s["cells"],quantifiers[len(path)])
    result={"version":"recursive-real-cad/v1","dimension":n,
            "polynomials":[p.rows(f,True) for f in fs],
            "projection":[[p.rows(f,True) for f in level] for level in levels[:-1]],
            "formula":[[atom[:] for atom in clause] for clause in formula],
            "quantifiers":quantifiers[:],"bits":bits,"stacks":stacks,
            "truth":by_path[()]["truth"],
            "scope":"closed_rational_real_polynomial_sentences"}
    if derivative_levels:
        result["version"]="recursive-real-cad/derivative-v1"
        result["derivative_levels"]=derivative_levels
    return result


def decide(polynomials,formula,quantifiers,bits=8):
    return _build(polynomials,formula,quantifiers,bits)


def verify(polynomials,formula,quantifiers,bits,c):
    """Reconstruct projection and check supplied root covers at all levels."""
    try:
        return c==_build(polynomials,formula,quantifiers,bits,c)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError):
        return False


def nonnegative_on_set(n,inequalities,equalities,target,bits=8):
    if type(n) is not int or n<1 or type(inequalities) is not list or type(equalities) is not list:
        raise ValueError("positive dimension and constraint lists required")
    fs=inequalities+equalities+[target]
    atoms=[[i,">="] for i in range(len(inequalities))]
    atoms += [[i,"="] for i in range(len(inequalities),len(fs)-1)]
    atoms += [[len(fs)-1,"<"]]
    c=decide(fs,[atoms],["exists"]*n,bits)
    return {"version":"recursive-nonnegativity/v1","counterexample_search":c,
            "status":"counterexample" if c["truth"] else "nonnegative_on_set"}


def verify_nonnegative(n,inequalities,equalities,target,bits,c):
    try:
        fs=inequalities+equalities+[target]
        atoms=[[i,">="] for i in range(len(inequalities))]
        atoms += [[i,"="] for i in range(len(inequalities),len(fs)-1)]
        atoms += [[len(fs)-1,"<"]]
        q=c["counterexample_search"]
        return verify(fs,[atoms],["exists"]*n,bits,q) and c=={
            "version":"recursive-nonnegativity/v1","counterexample_search":q,
            "status":"counterexample" if q["truth"] else "nonnegative_on_set"}
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
