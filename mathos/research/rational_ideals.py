"""Sparse rational polynomial ideals with Buchberger certificates.

Lexicographic monomial order on a caller-declared finite variable universe.
Basis generation carries polynomial combinations of the original generators.
The checker tests both ideal inclusions and all Buchberger critical pairs.
"""
from fractions import Fraction
from itertools import combinations
from mathos.research.analytic_intervals import rational, pack, unpack


def polynomial(n,terms):
    if type(n) is not int or n<0 or type(terms) is not list:
        raise ValueError("invalid polynomial")
    p={}
    for term in terms:
        if type(term) not in (list,tuple) or len(term)!=2:
            raise ValueError("invalid monomial term")
        m,c=term
        if (type(m) not in (list,tuple) or len(m)!=n or
                any(type(i) is not int or i<0 for i in m)):
            raise ValueError("invalid exponent vector")
        m=tuple(m)
        p[m]=p.get(m,Fraction(0))+rational(c)
    return {m:c for m,c in p.items() if c}


def _serialize(p):
    return [[list(m),pack(c)] for m,c in sorted(p.items(),reverse=True)]


def _deserialize(n,rows):
    p=polynomial(n,[[m,unpack(c)] for m,c in rows])
    if _serialize(p)!=rows:
        raise ValueError("noncanonical polynomial")
    return p


def _add(p,q):
    r=p.copy()
    for m,c in q.items():
        r[m]=r.get(m,Fraction(0))+c
        if not r[m]:
            del r[m]
    return r


def _shift(p,m,c):
    if not c:
        return {}
    return {tuple(x+y for x,y in zip(k,m)):v*c for k,v in p.items()}


def _mul(p,q):
    out={}
    for m,c in q.items():
        out=_add(out,_shift(p,m,c))
    return out


def _sub(p,q):
    return _add(p,{m:-c for m,c in q.items()})


def _diff(a,b):
    return tuple(x-y for x,y in zip(a,b))


def _divide(p,basis):
    """Multivariate division, returning quotients and reduced remainder."""
    work=p.copy()
    quotients=[{} for _ in basis]
    remainder={}
    leads=[max(g) for g in basis]
    while work:
        m=max(work)
        c=work[m]
        for i,(g,l) in enumerate(zip(basis,leads)):
            d=_diff(m,l)
            if min(d,default=0)<0:
                continue
            factor=c/g[l]
            quotients[i]=_add(quotients[i],{d:factor})
            work=_sub(work,_shift(g,d,factor))
            break
        else:
            remainder[m]=work.pop(m)
    return quotients,remainder


def _spoly(a,b):
    u,v=max(a),max(b)
    lcm=tuple(max(x,y) for x,y in zip(u,v))
    x,y=_diff(lcm,u),_diff(lcm,v)
    return _sub(_shift(a,x,1/a[u]),_shift(b,y,1/b[v])),x,y


def _combine(qs,gs):
    out={}
    for q,g in zip(qs,gs):
        out=_add(out,_mul(q,g))
    return out


def _monic(p,rep,n):
    z=(0,)*n
    scale=1/p[max(p)]
    return _shift(p,z,scale),[_shift(q,z,scale) for q in rep]


def groebner(n,generators):
    """Compute a lex Gröbner basis with original-generator provenance.

    No fixed iteration, degree, variable-count or basis-size cap. Buchberger
    termination follows from the ascending-chain condition on monomial ideals;
    practical degree and coefficient growth can be enormous.
    """
    if type(n) is not int or n<0 or type(generators) is not list:
        raise ValueError("invalid ideal")
    original=[polynomial(n,g) for g in generators]
    z=(0,)*n
    basis,reps=[],[]
    for i,g in enumerate(original):
        if not g:
            continue
        rep=[{z:Fraction(1)} if j==i else {} for j in range(len(original))]
        g,rep=_monic(g,rep,n)
        basis.append(g)
        reps.append(rep)
    j=1
    while j<len(basis):
        for i in range(j):
            s,x,y=_spoly(basis[i],basis[j])
            q,r=_divide(s,basis)
            if not r:
                continue
            rep=[_sub(_shift(a,x,1/basis[i][max(basis[i])]),
                      _shift(b,y,1/basis[j][max(basis[j])]))
                 for a,b in zip(reps[i],reps[j])]
            for factor,old in zip(q,reps):
                rep=[_sub(a,_mul(factor,b)) for a,b in zip(rep,old)]
            r,rep=_monic(r,rep,n)
            basis.append(r)
            reps.append(rep)
        j+=1
    return {"version":"rational-groebner/v1","variables":n,
            "generators":[_serialize(g) for g in original],
            "basis":[_serialize(g) for g in basis],
            "provenance":[[_serialize(q) for q in rep] for rep in reps]}


def _verified_basis(n,generators,cert):
    if (type(n) is not int or n<0 or type(generators) is not list or
            set(cert)!={"version","variables","generators","basis","provenance"}
            or cert["version"]!="rational-groebner/v1" or cert["variables"]!=n
            or type(cert["basis"]) is not list or type(cert["provenance"]) is not list
            or len(cert["basis"])!=len(cert["provenance"])):
        raise ValueError("invalid basis certificate")
    original=[polynomial(n,g) for g in generators]
    if cert["generators"]!=[_serialize(g) for g in original]:
        raise ValueError("wrong generators")
    basis=[_deserialize(n,g) for g in cert["basis"]]
    for g,row in zip(basis,cert["provenance"]):
        if not g or g[max(g)]!=1 or type(row) is not list or len(row)!=len(original):
            raise ValueError("invalid basis polynomial or provenance")
        rep=[_deserialize(n,q) for q in row]
        if _combine(rep,original)!=g:
            raise ValueError("basis polynomial not witnessed in ideal")
    if any(_divide(g,basis)[1] for g in original):
        raise ValueError("original ideal not contained in basis ideal")
    for a,b in combinations(basis,2):
        if _divide(_spoly(a,b)[0],basis)[1]:
            raise ValueError("unresolved critical pair")
    return basis


def verify_groebner(n,generators,cert):
    try:
        _verified_basis(n,generators,cert)
        return True
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError):
        return False


def membership(n,generators,target,cert):
    """Exact ideal membership; not radical or geometric vanishing membership."""
    basis=_verified_basis(n,generators,cert)
    p=polynomial(n,target)
    q,r=_divide(p,basis)
    return {"version":"rational-ideal-membership/v1","target":_serialize(p),
            "quotients":[_serialize(x) for x in q],"remainder":_serialize(r),
            "status":"member" if not r else "not_member"}


def verify_membership(n,generators,target,cert,result):
    try:
        basis=_verified_basis(n,generators,cert)
        if (set(result)!={"version","target","quotients","remainder","status"}
                or result["version"]!="rational-ideal-membership/v1"
                or type(result["quotients"]) is not list
                or len(result["quotients"])!=len(basis)):
            return False
        p=polynomial(n,target)
        if result["target"]!=_serialize(p):
            return False
        q=[_deserialize(n,x) for x in result["quotients"]]
        r=_deserialize(n,result["remainder"])
        if _add(_combine(q,basis),r)!=p:
            return False
        # A remainder must contain no term divisible by a leading monomial.
        for m in r:
            if any(min(_diff(m,max(g)),default=0)>=0 for g in basis):
                return False
        return result["status"]==("member" if not r else "not_member")
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError):
        return False
