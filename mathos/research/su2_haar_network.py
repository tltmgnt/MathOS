"""Exact fundamental SU(2) character networks via quaternion Haar moments.

Haar on SU(2) is uniform probability on S^3. A signed one-based
edge index denotes q or q^-1. Trace is twice the scalar component.
No discretization of the group is used.
"""
from fractions import Fraction as Q
from itertools import product
from math import prod
from mathos.research.analytic_intervals import pack
from mathos.research.polynomial_forms import _same
from mathos.research import cubical_z2_gauge as cg

CAP=250000
WORK=3000000


def _put(A,k,v):
    if v:
        t=A.get(k,0)+v
        if t:
            A[k]=t
        elif k in A:
            del A[k]
    if len(A)>CAP:
        raise ValueError("network polynomial support cap exceeded")


def _basis(a,b):
    if not a or not b:
        return a or b,1
    if a==b:
        return 0,-1
    return 6-a-b,1 if (a,b) in ((1,2),(2,3),(3,1)) else -1


def _trace(word):
    A={(0,()):1}
    for e in word:
        B={}
        for (a,k),v in A.items():
            for b in range(4):
                c,s=_basis(a,b)
                z=4*(abs(e)-1)+b
                _put(B,(c,tuple(sorted(k+(z,)))),v*s*(-1 if e<0 and b else 1))
        A=B
    return {k:2*v for (a,k),v in A.items() if a==0}


def moment(exponents):
    if (type(exponents) is not list or len(exponents)!=4
            or any(type(e) is not int or not 0<=e<=64 for e in exponents)):
        raise ValueError("four bounded natural exponents required")
    if any(e%2 for e in exponents):
        return Q(0)
    d=sum(exponents)//2
    num=prod(prod(range(1,e,2)) for e in exponents)
    return Q(num,prod(4+2*j for j in range(d)))


def _split(k,e):
    ex=[0]*4
    rest=[]
    for i in k:
        if i//4==e:
            ex[i%4]+=1
        else:
            rest.append(i)
    return tuple(ex),tuple(rest)


def _groups(A,e):
    G={}
    for k,c in A.items():
        ex,rest=_split(k,e)
        parity=tuple(i%2 for i in ex)
        G.setdefault(parity,[]).append((ex,rest,c))
    return G


def _multiply(A,B):
    if len(A)*len(B)>WORK:
        raise ValueError("network contraction work cap exceeded")
    C={}
    for k,c in A.items():
        for l,d in B.items():
            _put(C,tuple(sorted(k+l)),c*d)
    return C


def _contract(A,B,e):
    G,H=_groups(A,e),_groups(B,e)
    C={}
    work=0
    cache={}
    for parity,rows in G.items():
        others=H.get(parity,[])
        work+=len(rows)*len(others)
        if work>WORK:
            raise ValueError("network contraction work cap exceeded")
        for x,k,c in rows:
            for y,l,d in others:
                ex=tuple(a+b for a,b in zip(x,y))
                if ex not in cache:
                    cache[ex]=moment(list(ex))
                _put(C,tuple(sorted(k+l)),c*d*cache[ex])
    return C


def _tree_reduce(shape,words):
    # A spanning forest of the support graph suffices. For invariant
    # closed-loop traces its links may be set to identity, with the
    # remaining independent Haar variables unchanged.
    V,E,_=cg.geometry(shape)
    parent={v:v for v in V}
    def root(v):
        while parent[v]!=v:
            v=parent[v]
        return v
    tree=set()
    for j in sorted({abs(e) for w in words for e in w}):
        v,i=E[j-1]
        u=v[:i]+(v[i]+1,)+v[i+1:]
        a,b=root(v),root(u)
        if a!=b:
            parent[a]=b
            tree.add(j)
    return [[e for e in w if abs(e) not in tree] for w in words],sorted(tree)


def _integral(words,shape=None):
    if shape is not None:
        words,_=_tree_reduce(shape,words)
    F=[_trace(w) for w in words]
    trace=[]
    while F:
        supports=[{i//4 for k in A for i in k} for A in F]
        edges=set().union(*supports)
        if not edges:
            return prod(A.get((),0) for A in F),trace
        e=min(edges,key=lambda x:(prod(len(A) for A,S in zip(F,supports) if x in S),x))
        ids=[j for j,S in enumerate(supports) if e in S]
        involved=[F[j] for j in ids]
        F=[A for j,A in enumerate(F) if j not in ids]
        while len(involved)>2:
            involved.sort(key=len)
            involved.append(_multiply(involved.pop(0),involved.pop(0)))
        A=involved[0]
        B=involved[1] if len(involved)==2 else {():1}
        C=_contract(A,B,e)
        trace.append([e+1,len(A),len(B),len(C)])
        if not C:
            return Q(0),trace
        F.append(C)
    return Q(1),trace


def plaquette_words(shape):
    _,E,P=cg.geometry(shape)
    ix={e:i+1 for i,e in enumerate(E)}
    def shift(v,i):
        return v[:i]+(v[i]+1,)+v[i+1:]
    return [[ix[v,i],ix[shift(v,i),j],-ix[shift(v,j),i],-ix[v,j]] for v,i,j,_ in P]


def _validate(shape,words):
    _,E,_=cg.geometry(shape)
    if type(words) is not list or len(words)>8:
        raise ValueError("at most eight fundamental trace insertions required")
    for w in words:
        if (type(w) is not list or not 1<=len(w)<=8
                or any(type(e) is not int or not 1<=abs(e)<=len(E) for e in w)):
            raise ValueError("bounded signed edge word required")
        ends=[]
        for e in w:
            v,i=E[abs(e)-1]
            u=v[:i]+(v[i]+1,)+v[i+1:]
            ends.append((v,u) if e>0 else (u,v))
        if any(a[1]!=b[0] for a,b in zip(ends,ends[1:]+ends[:1])):
            raise ValueError("closed directed loop required")


def network(shape,words):
    _validate(shape,words)
    value,trace=_integral(words,shape)
    _,tree=_tree_reduce(shape,words)
    if abs(value)>2**len(words):
        raise ArithmeticError("character bound failed")
    return {"schema":"su2-fundamental-haar-network/v1","shape":shape[:],
            "words":words,"tree_gauge_links":tree,"haar_integral":pack(value),"contraction_trace":trace,
            "scope":"exact compact SU2 Haar integrals of bounded closed fundamental trace networks"}


def verify_network(shape,words,c):
    try:
        return _same(c,network(shape,words))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
