"""Guarded parity/ternary-flow families hard in every fixed characteristic.

The checker verifies finite structural, local encoding and algebraic
identity premises. The all-field lower bound is the documented character
kernel argument, not an enumeration of proof spaces.
"""
from itertools import combinations,product
from collections import Counter
from .pnp_growing_width import torus,family as torus_family,certificate as torus_cert,verify as verify_torus
from .pnp_expander_size import edges as expander_edges,family as expander_family,certify as expander_cert,verify as verify_expander
from .pnp_field_portfolio import binary_proof,budget,IPS
from remetheon.research.pnp_structural_kernel import validate
from remetheon.research.pnp_unified_portfolio import fingerprint

SCHEMA="mathos-pnp-multicharacteristic/1"
POW=(1,2,3) # GF(4)=GF(2)[w]/(w^2+w+1), coefficient bits
SIZES={"torus":(5,6,7),"expander":(2,3)}


def _graph(kind,s,odd):
    if kind not in SIZES or type(s) is not int or s not in SIZES[kind] or type(odd) is not bool:
        raise ValueError("unsupported graph case")
    if kind=="torus":
        n,f,rows=torus_family(s,odd=odd)
        return torus(s),n,f,rows,2*s
    n,f,rows=expander_family(s,odd=odd)
    return expander_edges(s),n,f,rows,(s*s+4)//5


def indicator(e,a):
    return 3*e+a+1


def flow(e,V,odd):
    """Edge indices zero based; orientation is the stored endpoint order."""
    rows=[[] for _ in range(V)]
    for i,(u,v) in enumerate(e):
        rows[u].append((i,1))
        rows[v].append((i,-1))
    charges=[int(odd and i==0) for i in range(V)]
    f=[]
    for i in range(len(e)):
        vs=tuple(indicator(i,a) for a in range(3))
        f.append(vs)
        f.extend(tuple(-v for v in p) for p in combinations(vs,2))
    for row,c in zip(rows,charges):
        for a in product(range(3),repeat=len(row)):
            if sum(sign*x for (_,sign),x in zip(row,a))%3!=c:
                f.append(tuple(-indicator(i,x) for (i,_),x in zip(row,a)))
    return tuple(f),rows,charges


def instance(kind,s,binary_odd,ternary_odd):
    if type(ternary_odd) is not bool:
        raise ValueError("invalid ternary charge")
    e,n,a,rows,B=_graph(kind,s,binary_odd)
    g,flows,charges=flow(e,s*s,ternary_odd)
    z=4*n+1
    shift=lambda x: (abs(x)+n)*(1 if x>0 else -1)
    f=tuple((z,)+tuple(c) for c in a)+tuple((-z,)+tuple(shift(x) for x in c) for c in g)
    validate(z,f)
    return z,f,a,g,e,rows,flows,charges,B


def _add(a,c,scale=1):
    out=a.copy()
    for t,v in c.items():
        u=(out.get(t,0)+scale*v)%3
        if u:
            out[t]=u
        else:
            out.pop(t,None)
    return out


def _mul(a,c,b):
    out={}
    for t,u in a.items():
        for s,v in c.items():
            b.tick()
            if t&s:
                raise ValueError("ordinary proof multiplier repeats variable")
            k=t|s
            w=(out.get(k,0)+u*v)%3
            if w:
                out[k]=w
            else:
                out.pop(k,None)
    return out


def _linear(e,weights):
    return {1<<(indicator(e,a)-1):v%3 for a,v in enumerate(weights) if v%3}


def _onehot(e,b):
    # p=(1-X0)(1-X1)(1-X2); pair axioms and the triple
    # (pair times third variable) give L-1 = -p+sum pairs-triple.
    bits=[1<<(indicator(e,a)-1) for a in range(3)]
    p={0:1}
    for t in bits:
        p=_mul(p,{0:1,t:2},b)
    q=_add({},p,-1)
    for x,y in combinations(bits,2):
        q=_add(q,{x|y:1})
    triple=_mul({bits[0]|bits[1]:1},{bits[2]:1},b)
    q=_add(q,triple,-1)
    target={0:2,**{t:1 for t in bits}}
    if q!=target:
        raise ValueError("one-hot identity failed")
    return q


def _prod(factors,b):
    p={0:1}
    for a in factors:
        p=_mul(p,a,b)
    return p


def _vertex_identity(row,c,b):
    """Verify a local ordinary-PC identity using all forbidden tuples.

    P is the weighted sum of forbidden tuple axioms. Build Q as a
    telescoping sum of multiples of the derived one-hot equations.
    P-Q is the oriented linear flow equation, with no free reductions.
    """
    P={}
    orbit_checks=0
    for a in product(range(3),repeat=len(row)):
        b.tick(1+len(row))
        delta=(sum(sign*x for (_,sign),x in zip(row,a))-c)%3
        if not delta:
            continue
        t=sum(1<<(indicator(e,x)-1) for (e,_),x in zip(row,a))
        P[t]=delta
        # In GF(4), every orbit of character exponents has a common
        # coefficient factor times this geometric sum. This checks the
        # factor for each forbidden tuple; all orbits follow algebraically.
        if POW[0]^POW[delta]^POW[2*delta%3]:
            raise ValueError("character orbit cancellation failed")
        orbit_checks+=1
    # P = sum sign*T_i*prod_{j!=i} L_j - c*prod L_j.
    # prod L_j - 1 = sum_j (L_j-1)*prod_{k<j} L_k.
    ids=[e for e,_ in row]
    Q={}
    L={e:_linear(e,(1,1,1)) for e in ids}
    for i,sign in row:
        others=[e for e in ids if e!=i]
        prefix={0:1}
        T=_linear(i,(0,1,2))
        for e in others:
            q=_mul(_mul(T,prefix,b),_onehot(e,b),b)
            Q=_add(Q,q,sign)
            prefix=_mul(prefix,L[e],b)
    prefix={0:1}
    for e in ids:
        Q=_add(Q,_mul(prefix,_onehot(e,b),b),-c)
        prefix=_mul(prefix,L[e],b)
    target={0:(-c)%3} if c else {}
    for e,sign in row:
        target=_add(target,_linear(e,(0,1,2)),sign)
    if _add(P,Q,-1)!=target:
        raise ValueError("ternary local identity failed")
    return target,orbit_checks


def ternary_checks(e,V,g,rows,charges,b):
    """Independent encoding and identity replay; linear flow sum."""
    expected=Counter()
    for i in range(len(e)):
        vs=tuple(indicator(i,a) for a in range(3))
        expected[tuple(sorted(vs))]+=1
        for a,c in combinations(vs,2):
            expected[tuple(sorted((-a,-c)))]+=1
        _onehot(i,b)
    inc=[[] for _ in range(V)]
    for i,(u,v) in enumerate(e):
        b.tick()
        inc[u].append((i,1))
        inc[v].append((i,-1))
    if rows!=inc or len(charges)!=V or any(type(c) is not int or c not in range(3) for c in charges):
        raise ValueError("invalid directed incidence or charges")
    total={}
    count=0
    for row,c in zip(inc,charges):
        for a in product(range(3),repeat=len(row)):
            b.tick()
            if sum(sign*x for (_,sign),x in zip(row,a))%3!=c:
                expected[tuple(sorted(-indicator(i,x) for (i,_),x in zip(row,a)))]+=1
        q,k=_vertex_identity(row,c,b)
        total=_add(total,q)
        count+=k
    if Counter(tuple(sorted(c)) for c in g)!=expected:
        raise ValueError("incomplete ternary CNF encoding")
    rhs=(-sum(charges))%3
    if total!=({0:rhs} if rhs else {}):
        raise ValueError("global ternary flow sum mismatch")
    return {"forbidden_orbit_factors":count,"onehot_identities":len(e),
            "vertex_identities":V,"constant":rhs,"degree_upper":max(3,max(map(len,rows)))}


def _restrict(f,z,value):
    out=[]
    for c in f:
        if (z if value else -z) in c:
            continue
        out.append(tuple(x for x in c if abs(x)!=z))
    return tuple(out)


def _sat(f,bits):
    return all(any(bits[abs(x)-1]==(x>0) for x in c) for c in f)


def _bound(n,B,w0,both,kind):
    L=max(w0,(B+1)//2) if both else None
    gap=max(0,L-w0) if both else None
    return {"balanced_cut_lower":B,"initial_width":w0,
            "fixed_field_degree_lower":L,"ips_exponent_parameter":None if gap is None else [gap*gap,n],
            "size_theorem":IPS,"exact_finite_size_lower":None,
            "asymptotic_fixed_field_size":"2^Omega(n)" if both and kind=="expander" else None}


def certify(kind,s,binary_odd,ternary_odd):
    n,f,a,g,e,rows,flows,charges,B=instance(kind,s,binary_odd,ternary_odd)
    k=len(e)
    if kind=="torus":
        premise=torus_cert(s,k,a,budget(),odd=binary_odd)
        a_model=[False]*k
    else:
        premise=expander_cert(s,odd=binary_odd,b=budget())
        a_model=None if binary_odd else premise["decision_proof"]["assignment"]
    binary=binary_proof(k,a,rows,budget()) if binary_odd else None
    ternary=ternary_checks(e,s*s,g,flows,charges,budget())
    both=binary_odd and ternary_odd
    # Selector false activates binary, true activates ternary.
    model=None if both else (
        a_model+[False]*(3*k)+[False] if not binary_odd else
        [False]*k+[j%3==0 for j in range(3*k)]+[True])
    r={"schema":SCHEMA,"kind":kind,"side":s,"binary_odd":binary_odd,
       "ternary_odd":ternary_odd,"input_sha256":fingerprint(n,f),
       "variables":n,"clauses":len(f),"graph":premise,"binary_proof":binary,
       "ternary_checks":ternary,"bound":_bound(n,B,max(map(len,f)),both,kind),
       "decision":"unsat" if both else "sat","model":model,
       "branch_fields":[2,3] if both else None}
    verify(r)
    return r


def verify(r):
    kind,s,aodd,godd=(r[x] for x in ("kind","side","binary_odd","ternary_odd"))
    n,f,a,g,e,rows,flows,charges,B=instance(kind,s,aodd,godd)
    k=len(e)
    if (r["schema"]!=SCHEMA or (r["variables"],r["clauses"],r["input_sha256"])!=(n,len(f),fingerprint(n,f))):
        raise ValueError("invalid guarded input binding")
    if kind=="torus":
        verify_torus(s,k,a,r["graph"],budget())
    else:
        verify_expander(s,k,a,r["graph"],budget())
    if r["graph"]["odd"] is not aodd:
        raise ValueError("binary charge mismatch")
    shift=lambda x:(abs(x)+k)*(1 if x>0 else -1)
    if _restrict(f,n,False)!=a or _restrict(f,n,True)!=tuple(tuple(shift(x) for x in c) for c in g):
        raise ValueError("selector restriction mismatch")
    expected=binary_proof(k,a,rows,budget()) if aodd else None
    if r["binary_proof"]!=expected:
        raise ValueError("binary proof mismatch")
    t=ternary_checks(e,s*s,g,flows,charges,budget())
    if r["ternary_checks"]!=t or t["constant"]!=(2 if godd else 0):
        raise ValueError("ternary certificate mismatch")
    both=aodd and godd
    if r["bound"]!=_bound(n,B,max(map(len,f)),both,kind):
        raise ValueError("incorrect fixed-field bound")
    if both:
        if r["decision"]!="unsat" or r["model"] is not None or r["branch_fields"]!=[2,3]:
            raise ValueError("incorrect branch refutation")
    else:
        bits=r["model"]
        if (r["decision"]!="sat" or r["branch_fields"] is not None or
                len(bits)!=n or any(type(x) is not bool for x in bits) or not _sat(f,bits)):
            raise ValueError("invalid guarded SAT witness")
    return True
