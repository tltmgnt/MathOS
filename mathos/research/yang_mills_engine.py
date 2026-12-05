"""Exact rational SU(n) gauge configurations on finite periodic lattices.

The Wilson action is a classical finite-lattice observable, not a
constructive quantum Yang-Mills measure or continuum-limit proof.
"""
from fractions import Fraction
from itertools import product, combinations
from mathos.research.analytic_intervals import rational, pack

Z=(Fraction(0),Fraction(0))
O=(Fraction(1),Fraction(0))


def _add(a,b):
    return a[0]+b[0],a[1]+b[1]


def _neg(a):
    return -a[0],-a[1]


def _mul(a,b):
    return a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]


def _conj(a):
    return a[0],-a[1]


def _div(a,b):
    d=b[0]**2+b[1]**2
    x,y=_mul(a,_conj(b))
    return x/d,y/d


def _sum(xs):
    out=Z
    for x in xs:
        out=_add(out,x)
    return out


def _matrix(n,rows):
    if (type(n) is not int or n<2 or type(rows) not in (list,tuple) or len(rows)!=n
            or any(type(r) not in (list,tuple) or len(r)!=n for r in rows)):
        raise ValueError("invalid color matrix shape")
    result=[]
    for r in rows:
        line=[]
        for z in r:
            if type(z) not in (list,tuple) or len(z)!=2:
                raise ValueError("complex entry must be an exact rational pair")
            line.append(tuple(rational(x) for x in z))
        result.append(tuple(line))
    return tuple(result)


def identity(n):
    if type(n) is not int or n<2:
        raise ValueError("SU(n) requires n>=2")
    return tuple(tuple(O if i==j else Z for j in range(n)) for i in range(n))


def _mm(a,b):
    n=len(a)
    return tuple(tuple(_sum(_mul(a[i][k],b[k][j]) for k in range(n))
                       for j in range(n)) for i in range(n))


def _dagger(a):
    return tuple(tuple(_conj(a[j][i]) for j in range(len(a))) for i in range(len(a)))


def _trace(a):
    return _sum(a[i][i] for i in range(len(a)))


def _det(a):
    r=[list(row) for row in a]
    d=O
    for i in range(len(r)):
        p=next((j for j in range(i,len(r)) if r[j][i]!=Z),None)
        if p is None:
            return Z
        if p!=i:
            r[i],r[p]=r[p],r[i]
            d=_neg(d)
        pivot=r[i][i]
        d=_mul(d,pivot)
        for j in range(i+1,len(r)):
            if r[j][i]!=Z:
                q=_div(r[j][i],pivot)
                for k in range(i+1,len(r)):
                    r[j][k]=_add(r[j][k],_neg(_mul(q,r[i][k])))
                r[j][i]=Z
    return d


def special_unitary(n,rows):
    a=_matrix(n,rows)
    if _mm(_dagger(a),a)!=identity(n) or _det(a)!=O:
        raise ValueError("matrix is not special unitary")
    return a


def lie_element(n,rows):
    a=_matrix(n,rows)
    if _trace(a)!=Z or any(a[i][j]!=_neg(_conj(a[j][i]))
                           for i in range(n) for j in range(n)):
        raise ValueError("matrix is not traceless anti-Hermitian")
    return a


def commutator(n,a,b):
    a,b=lie_element(n,a),lie_element(n,b)
    ab,ba=_mm(a,b),_mm(b,a)
    return lie_element(n,tuple(tuple(_add(x,_neg(y)) for x,y in zip(r,s))
                               for r,s in zip(ab,ba)))


def _shape(shape):
    if type(shape) is not list or not shape or any(type(x) is not int or x<1 for x in shape):
        raise ValueError("expected positive lattice extents")
    return tuple(shape)


def _site(shape,x):
    if (type(x) not in (tuple,list) or len(x)!=len(shape) or
            any(type(v) is not int or not 0<=v<d for v,d in zip(x,shape))):
        raise ValueError("invalid periodic site")
    return tuple(x)


def _step(shape,x,mu,sign=1):
    return tuple((v+sign)%shape[i] if i==mu else v for i,v in enumerate(x))


def _links(n,shape,rows):
    if type(rows) is not list:
        raise ValueError("expected sparse link rows")
    out={}
    seen=set()
    for row in rows:
        if type(row) is not dict or set(row)!={"x","mu","u"}:
            raise ValueError("invalid link row")
        x,mu=_site(shape,row["x"]),row["mu"]
        if type(mu) is not int or not 0<=mu<len(shape) or (x,mu) in seen:
            raise ValueError("invalid or repeated oriented link")
        seen.add((x,mu))
        u=special_unitary(n,row["u"])
        if u!=identity(n):
            out[x,mu]=u
    return out


def _gauge(n,shape,rows):
    if type(rows) is not list:
        raise ValueError("expected sparse gauge rows")
    out={}
    for row in rows:
        if type(row) is not dict or set(row)!={"x","g"}:
            raise ValueError("invalid gauge row")
        x=_site(shape,row["x"])
        if x in out:
            raise ValueError("duplicate gauge site")
        out[x]=special_unitary(n,row["g"])
    return out


def _sites(shape):
    return product(*(range(d) for d in shape))


def _packed(a):
    return [[ [pack(x),pack(y)] for x,y in row] for row in a]


def _configuration(n,shape,links):
    return [{"x":list(x),"mu":mu,"u":_packed(u)} for (x,mu),u in sorted(links.items())]


def _plaquette(n,shape,links,x,mu,nu):
    e=identity(n)
    u=links.get((x,mu),e)
    v=links.get((_step(shape,x,mu),nu),e)
    w=links.get((_step(shape,x,nu),mu),e)
    z=links.get((x,nu),e)
    return _mm(_mm(_mm(u,v),_dagger(w)),_dagger(z))


def _action(n,shape,links):
    rows=[]
    total=Fraction(0)
    for x in _sites(shape):
        for mu,nu in combinations(range(len(shape)),2):
            p=_plaquette(n,shape,links,x,mu,nu)
            t=_trace(p)
            contribution=1-t[0]/n
            if contribution<0 or contribution>2:
                raise ArithmeticError("unitary plaquette trace outside action bound")
            total+=contribution
            rows.append({"x":list(x),"mu":mu,"nu":nu,"trace":[pack(z) for z in t],
                         "holonomy":_packed(p)})
    return rows,total


def action(n,shape,links):
    shape=_shape(shape)
    identity(n)
    links=_links(n,shape,links)
    rows,total=_action(n,shape,links)
    return {"version":"rational-wilson/v1","colors":n,"shape":list(shape),
            "links":_configuration(n,shape,links),"plaquettes":rows,"action":pack(total)}


def verify_action(n,shape,links,cert):
    try:
        return cert==action(n,shape,links)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def gauge_transform(n,shape,links,gauges):
    shape=_shape(shape)
    e=identity(n)
    links,g=_links(n,shape,links),_gauge(n,shape,gauges)
    out=[]
    for x in _sites(shape):
        for mu in range(len(shape)):
            u=_mm(_mm(g.get(x,e),links.get((x,mu),e)),
                  _dagger(g.get(_step(shape,x,mu),e)))
            if u!=e:
                out.append({"x":list(x),"mu":mu,"u":u})
    return out


def gauge_certificate(n,shape,links,gauges):
    shape=_shape(shape)
    e=identity(n)
    g=_gauge(n,shape,gauges)
    changed=gauge_transform(n,list(shape),links,gauges)
    a,b=_links(n,shape,links),_links(n,shape,changed)
    for x in _sites(shape):
        for mu,nu in combinations(range(len(shape)),2):
            p=_plaquette(n,shape,a,x,mu,nu)
            q=_plaquette(n,shape,b,x,mu,nu)
            if q!=_mm(_mm(g.get(x,e),p),_dagger(g.get(x,e))):
                raise ArithmeticError("plaquette covariance failed")
    before,after=action(n,list(shape),links),action(n,list(shape),changed)
    if before["action"]!=after["action"]:
        raise ArithmeticError("gauge invariance failed")
    return {"version":"rational-gauge/v1","before":before,"after":after,
            "gauges":[{"x":list(x),"g":_packed(u)} for x,u in sorted(g.items())]}


def verify_gauge(n,shape,links,gauges,cert):
    try:
        return cert==gauge_certificate(n,shape,links,gauges)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def covariant_laplacian(n,shape,links):
    """Realification of the classical fundamental-representation lattice Laplacian.

    Quadratic form: sum_(x,mu) ||v_x - U_(x,mu) v_(x+mu)||^2.
    Not the quantum physical Hamiltonian of Yang-Mills theory.
    """
    from mathos.research.rational_cohomology import matrix
    shape=_shape(shape)
    e=identity(n)
    links=_links(n,shape,links)
    sites=list(_sites(shape))
    indices={x:i for i,x in enumerate(sites)}
    size=2*n*len(sites)
    H=[[Fraction(0) for _ in range(size)] for _ in range(size)]
    for x in sites:
        for mu in range(len(shape)):
            y=_step(shape,x,mu)
            a,b=2*n*indices[x],2*n*indices[y]
            u=links.get((x,mu),e)
            for i in range(2*n):
                H[a+i][a+i]+=1
                H[b+i][b+i]+=1
            for i in range(n):
                for j in range(n):
                    r,s=u[i][j]
                    for di,dj,c in ((0,0,r),(0,1,-s),(1,0,s),(1,1,r)):
                        p,q=a+2*i+di,b+2*j+dj
                        H[p][q]-=c
                        H[q][p]-=c
    return matrix(size,size,H)
