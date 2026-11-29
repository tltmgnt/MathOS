"""Two-variable cylindrical algebraic decomposition over Q.

Projection records exceptional factors of exact Euclidean computations
over Q(x). Lifting uses ordered rational functions at isolated real
algebraic base points, including degree drops and nullified polynomials.
"""
from fractions import Fraction as Q
from mathos.research import real_algebraic_qe as a
from mathos.research.analytic_intervals import rational,pack,unpack

ONE={0:Q(1)}


def _read(rows):
    if type(rows) is not list:
        raise ValueError("bivariate polynomial list required")
    f={}
    seen=set()
    for r in rows:
        if type(r) is not dict or set(r)!={"powers","coefficient"}:
            raise ValueError("invalid term")
        k=r["powers"]
        if type(k) is not list or len(k)!=2 or any(type(i) is not int or i<0 for i in k):
            raise ValueError("two natural exponents required")
        i,j=k
        if (i,j) in seen:
            raise ValueError("duplicate monomial")
        seen.add((i,j))
        z=rational(r["coefficient"])
        if z:
            f.setdefault(j,{})[i]=z
    return f


def _rows(f):
    return [{"powers":[i,j],"coefficient":pack(z)}
            for j,g in sorted(f.items()) for i,z in sorted(g.items())]


def _split(u,l,r):
    m=(l+r)/2
    step=(r-l)/4
    while not a._eval(u,m):
        m=(l+r)/2-step
        step/=2
    return m


def _interval_value(f,l,r):
    lo=hi=Q(0)
    for k,z in f.items():
        v=[l**k,r**k]
        if k and k%2==0 and l<=0<=r:
            v.append(Q(0))
        w=[z*x for x in v]
        lo+=min(w)
        hi+=max(w)
    return lo,hi


class _Field:
    def __init__(self,root=None,track=False):
        self.root=root
        self.factors={}
        self.track=track
        self.cache={}
        if root is not None:
            self.u,self.l,self.r=root
            self.chain=a._sturm(self.u)

    def sign(self,f):
        if not f:
            return 0
        if max(f)==0:
            return a._sign(f[0])
        if self.root is None:
            raise ValueError("ordering requires an algebraic base point")
        key=tuple(sorted(f.items()))
        if key in self.cache:
            return self.cache[key]
        common=a._gcd(self.u,f)
        if a._count(a._sturm(common),self.l,self.r):
            s=0
        else:
            while True:
                lo,hi=_interval_value(f,self.l,self.r)
                if lo>0 or hi<0:
                    s=1 if lo>0 else -1
                    break
                m=_split(self.u,self.l,self.r)
                if a._count(self.chain,self.l,m):
                    self.r=m
                else:
                    self.l=m
        self.cache[key]=s
        return s

    def make(self,n,d=None):
        d=ONE if d is None else d
        if self.root is not None:
            n=a._divrem(n,self.u)[1]
            d=a._divrem(d,self.u)[1]
            if not self.sign(d):
                raise ZeroDivisionError("algebraic denominator vanishes")
            if not self.sign(n):
                n={}
        elif not d:
            raise ZeroDivisionError("zero rational function denominator")
        if not n:
            d=ONE
        else:
            g=a._gcd(n,d)
            n,d=a._exact_div(n,g),a._exact_div(d,g)
            z=1/d[max(d)]
            n,d=a._scale(n,z),a._scale(d,z)
        if self.track:
            for f in (n,d):
                if f and max(f)>0:
                    f=a._monic(f)
                    self.factors[tuple(sorted(f.items()))]=f
        return _Element(self,n,d)


class _Element:
    def __init__(self,field,n,d):
        self.field,self.n,self.d=field,n,d

    def _coerce(self,b):
        if isinstance(b,_Element):
            if b.field is not self.field:
                raise ValueError("different coefficient fields")
            return b
        return self.field.make({0:Q(b)} if b else {})

    def __bool__(self):
        return bool(self.n)

    def __neg__(self):
        return self.field.make(a._scale(self.n,-1),self.d)

    def __add__(self,b):
        b=self._coerce(b)
        return self.field.make(a._add(a._mul(self.n,b.d),a._mul(b.n,self.d)),a._mul(self.d,b.d))

    __radd__=__add__

    def __sub__(self,b):
        return self+-self._coerce(b)

    def __rsub__(self,b):
        return self._coerce(b)+-self

    def __mul__(self,b):
        b=self._coerce(b)
        return self.field.make(a._mul(self.n,b.n),a._mul(self.d,b.d))

    __rmul__=__mul__

    def __truediv__(self,b):
        b=self._coerce(b)
        return self.field.make(a._mul(self.n,b.d),a._mul(self.d,b.n))

    def __rtruediv__(self,b):
        return self._coerce(b)/self

    def __pow__(self,k):
        if type(k) is not int or k<0:
            raise ValueError("natural exponent required")
        z=self._coerce(1)
        f=self
        while k:
            if k%2:
                z=z*f
            k//=2
            if k:
                f=f*f
        return z

    def _sign(self):
        return self.field.sign(self.n)*self.field.sign(self.d)

    def __lt__(self,b):
        return (self-b)._sign()<0

    def __gt__(self,b):
        return (self-b)._sign()>0

    def __abs__(self):
        return -self if self._sign()<0 else self


def _specialize(f,field):
    out={}
    for j,g in f.items():
        z=field.make(g)
        if z:
            out[j]=z
    return out


def _resultant(f,g):
    """Euclidean resultant over a field; constant and zero cases included."""
    if not f or not g:
        return Q(0)
    factor=Q(1)
    while True:
        m,n=max(f),max(g)
        if n==0:
            return factor*g[0]**m
        if m<n:
            factor*=(-1)**(m*n)
            f,g=g,f
            continue
        r=a._divrem(f,g)[1]
        if not r:
            return Q(0)
        factor=factor*((-1)**(m*n))*g[n]**(m-max(r))
        f,g=g,r


def resultant(first,second):
    """Resultant in y, represented as a rational polynomial in x."""
    field=_Field()
    z=_resultant(_specialize(_read(first),field),_specialize(_read(second),field))
    if not z:
        return []
    if isinstance(z,_Element):
        return a.rows(a._exact_div(z.n,z.d))
    return a.rows({0:z})


def _projection(fs):
    field=_Field(track=True)
    polys=[_specialize(f,field) for f in fs]
    # Record every nonzero rational-function numerator and denominator
    # of the squarefree union computation. On each open base cell all
    # these operations specialize with the same degrees and zero tests.
    u=a._union(polys)
    if max(u)>0:
        disc=_resultant(u,a._derivative(u))
        if not disc:
            raise ArithmeticError("union not squarefree")
    factors=list(field.factors.values())
    return sorted(factors,key=lambda f:tuple(sorted(f.items())))


def _fiber_bound(u):
    # Cauchy's bound with algebraic coefficients, enclosed rationally.
    B=Q(2)
    d=max(u)
    while any(abs(z/u[d])>B-2 for k,z in u.items() if k<d):
        B*=2
    return B


def _fiber_intervals(u,bits,B,provided=None):
    chain=a._sturm(u)
    eps=Q(1,1<<bits)
    count=a._count(chain,-B,B)
    if provided is not None:
        if len(provided)!=count:
            raise ValueError("incomplete fiber cover")
        previous=-B
        for l,r in provided:
            if not previous<=l<r<=B or r-l>eps or a._count(chain,l,r)!=1:
                raise ValueError("invalid fiber interval")
            previous=r
        return provided
    stack=[(-B,B,count)]
    result=[]
    while stack:
        l,r,n=stack.pop()
        if not n:
            continue
        if n==1 and r-l<=eps:
            result.append((l,r))
            continue
        m=_split(u,l,r)
        left=a._count(chain,l,m)
        right=a._count(chain,m,r)
        if left+right!=n:
            raise ArithmeticError("fiber count not conserved")
        stack.extend([(m,r,right),(l,m,left)])
    return result


def _decode_intervals(rows):
    if type(rows) is not list or any(type(r) is not list or len(r)!=2 for r in rows):
        raise ValueError("invalid interval list")
    return [tuple(map(unpack,r)) for r in rows]


def _truth(cells,quantifier):
    return (any(c["truth"] for c in cells) if quantifier=="exists"
            else all(c["truth"] for c in cells))


def _build(polynomials,formula,quantifiers,bits,provided=None):
    if type(polynomials) is not list or type(quantifiers) is not list or len(quantifiers)!=2 or any(q not in ("exists","forall") for q in quantifiers):
        raise ValueError("two ordered real quantifiers required")
    a._bits(bits)
    fs=[_read(f) for f in polynomials]
    a._formula(formula,len(fs))
    projection=_projection(fs)
    u=a._union(projection)
    base_intervals=(a._isolate(u,bits) if provided is None
                    else _decode_intervals(provided["base_intervals"]))
    a._check_intervals(u,base_intervals,bits)
    base=a._cells(projection,u,base_intervals)
    if provided is not None and len(provided["stacks"])!=len(base):
        raise ValueError("incomplete stack list")
    stacks=[]
    for i,b in enumerate(base):
        if b["kind"]=="root":
            l,r=base_intervals[b["index"]]
            field=_Field((u,l,r))
            fiber=[_specialize(f,field) for f in fs]
        else:
            x=unpack(b["sample"])
            fiber=[{j:v for j,g in f.items() if (v:=a._eval(g,x))} for f in fs]
        union=a._union(fiber)
        B=_fiber_bound(union)
        intervals=_fiber_intervals(union,bits,B,None if provided is None else
                                   _decode_intervals(provided["stacks"][i]["intervals"]))
        cells=a._cells(fiber,union,intervals)
        for cell in cells:
            cell["truth"]=a._truth(cell["signs"],formula)
        stacks.append({"base_cell":b,"intervals":[[pack(l),pack(r)] for l,r in intervals],
                       "fiber_degrees":[max(f,default=-1) for f in fiber],
                       "cells":cells,"truth":_truth(cells,quantifiers[1])})
    return {"version":"bivariate-real-cad/v1","polynomials":[_rows(f) for f in fs],
            "formula":[[atom[:] for atom in clause] for clause in formula],
            "quantifiers":quantifiers[:],"bits":bits,
            "projection":[a.rows(f,True) for f in projection],
            "base_polynomial":a.rows(u,True),
            "base_intervals":[[pack(l),pack(r)] for l,r in base_intervals],
            "stacks":stacks,"truth":_truth(stacks,quantifiers[0]),
            "scope":"parameter_free_two_real_variables"}


def decide(polynomials,formula,quantifiers,bits=8):
    return _build(polynomials,formula,quantifiers,bits)


def verify(polynomials,formula,quantifiers,bits,c):
    """Recompute projection and sign cells using supplied root covers."""
    try:
        return c==_build(polynomials,formula,quantifiers,bits,c)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError):
        return False


def nonnegative_on_set(inequalities,equalities,target,bits=8):
    if type(inequalities) is not list or type(equalities) is not list:
        raise ValueError("constraint lists required")
    fs=inequalities+equalities+[target]
    atoms=[[i,">="] for i in range(len(inequalities))]
    atoms += [[i,"="] for i in range(len(inequalities),len(fs)-1)]
    atoms += [[len(fs)-1,"<"]]
    c=decide(fs,[atoms],["exists","exists"],bits)
    return {"version":"bivariate-nonnegativity/v1","counterexample_search":c,
            "status":"counterexample" if c["truth"] else "nonnegative_on_set"}


def verify_nonnegative(inequalities,equalities,target,bits,c):
    try:
        fs=inequalities+equalities+[target]
        atoms=[[i,">="] for i in range(len(inequalities))]
        atoms += [[i,"="] for i in range(len(inequalities),len(fs)-1)]
        atoms += [[len(fs)-1,"<"]]
        q=c["counterexample_search"]
        return verify(fs,[atoms],["exists","exists"],bits,q) and c=={
            "version":"bivariate-nonnegativity/v1","counterexample_search":q,
            "status":"counterexample" if q["truth"] else "nonnegative_on_set"}
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
