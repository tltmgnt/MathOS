"""Exact spectral resolution of a finite rational symmetric block plus
an unbounded diagonal tail on l2(N). Eigenbasis witnesses are supplied,
not inferred from samples. The maximal weighted-l2 domain is essential.
Classical diagonal operator arguments justify self-adjointness and
compact resolvent; these are not full Lean refinements.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack,Grid
from mathos.research.polynomial_forms import _same
from mathos.research import rational_cohomology as rc


def _data(block,eigenvalues,basis,start,step,power):
    H=rc._read(block)
    n=H["rows"]
    if H["cols"]!=n or H!=rc._transpose(H):
        raise ValueError("symmetric square block required")
    if type(eigenvalues) is not list or len(eigenvalues)!=n:
        raise ValueError("one eigenvalue per column required")
    vals=list(map(rational,eigenvalues))
    B=rc._read(basis)
    if (B["rows"],B["cols"])!=(n,n):
        raise ValueError("complete square eigenbasis required")
    G=rc._mul(rc._transpose(B),B)
    if any(G["entries"][i][j]!=(0) for i in range(n) for j in range(n) if i!=j):
        raise ValueError("orthogonal eigenbasis required")
    norms=[G["entries"][i][i] for i in range(n)]
    if any(x<=0 for x in norms) or any(x<0 for x in vals):
        raise ValueError("nonzero basis columns and nonnegative spectrum required")
    target=rc.matrix(n,n,[[B["entries"][i][j]*vals[j] for j in range(n)] for i in range(n)])
    if rc._mul(H,B)!=target:
        raise ValueError("eigenvector equation failed")
    a,b=map(rational,(start,step))
    if a<=0 or b<=0 or type(power) is not int or power<1:
        raise ValueError("positive growing tail required")
    return H,vals,B,norms,a,b,power


def _record(H,vals,B,norms,a,b,p):
    return {"schema":"block-growing-diagonal/v1","block":rc._packed(H),
            "eigenvalues":list(map(pack,vals)),"basis":rc._packed(B),
            "basis_norms_squared":list(map(pack,norms)),
            "tail_start":pack(a),"tail_step":pack(b),"tail_power":p,
            "tail_formula":"a+b*j^p, j=0,1,...",
            "domain":"maximal l2 domain: sum_j (a+b*j^p)^2 |x_j|^2 finite",
            "kernel_dimension":sum(x==0 for x in vals),
            "positive_gap":pack(min([a]+[x for x in vals if x>0])),
            "scope":"orthogonal finite block plus unbounded diagonal tail"}


def spectral(block,eigenvalues,basis,start,step,power):
    return _record(*_data(block,eigenvalues,basis,start,step,power))


def verify_spectral(block,eigenvalues,basis,start,step,power,c):
    try:
        return _same(c,spectral(block,eigenvalues,basis,start,step,power))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _count(a,b,p,threshold):
    """Number of tail eigenvalues <= threshold, counting multiplicity."""
    if threshold<a:
        return 0
    lo,hi=0,1
    while a+b*hi**p<=threshold:
        lo,hi=hi,2*hi
    while hi-lo>1:
        mid=(lo+hi)//2
        if a+b*mid**p<=threshold:
            lo=mid
        else:
            hi=mid
    return lo+1


def projector(block,eigenvalues,basis,start,step,power,threshold):
    H,vals,B,norms,a,b,p=_data(block,eigenvalues,basis,start,step,power)
    t=rational(threshold)
    n=len(vals)
    keep=[j for j,x in enumerate(vals) if x<=t]
    P=rc.matrix(n,n,[[sum((B["entries"][i][j]*B["entries"][k][j]/norms[j] for j in keep),
                              Fraction(0)) for k in range(n)] for i in range(n)])
    if rc._mul(P,P)!=P or rc._transpose(P)!=P or rc._mul(P,H)!=rc._mul(H,P):
        raise ArithmeticError("spectral projection identity failed")
    count=_count(a,b,p,t)
    return {"schema":"block-spectral-projector/v1","operator":_record(H,vals,B,norms,a,b,p),
            "threshold":pack(t),"block_projector":rc._packed(P),"tail_count":count,
            "rank":len(keep)+count}


def verify_projector(block,eigenvalues,basis,start,step,power,threshold,c):
    try:
        return _same(c,projector(block,eigenvalues,basis,start,step,power,threshold))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def resolvent(block,eigenvalues,basis,start,step,power,shift,retained):
    """(H+s I)^-1 for s>0, exact block and finite-rank tail error.
    Retain tail indices 0,...,N-1; omitted norm is exactly
    1/(s+a+b*N^p), irrespective of the domain of H.
    """
    H,vals,B,norms,a,b,p=_data(block,eigenvalues,basis,start,step,power)
    s=rational(shift)
    if s<=0 or type(retained) is not int or retained<0:
        raise ValueError("positive shift and natural retained count required")
    n=len(vals)
    R=rc.matrix(n,n,[[sum((B["entries"][i][j]*B["entries"][k][j]/(norms[j]*(vals[j]+s))
                               for j in range(n)),Fraction(0)) for k in range(n)] for i in range(n)])
    A=rc.matrix(n,n,[[H["entries"][i][j]+(s if i==j else 0) for j in range(n)] for i in range(n)])
    I=rc.matrix(n,n,[[int(i==j) for j in range(n)] for i in range(n)])
    if rc._mul(A,R)!=I or rc._mul(R,A)!=I:
        raise ArithmeticError("resolvent inverse failed")
    return {"schema":"block-resolvent/v1","operator":_record(H,vals,B,norms,a,b,p),
            "shift":pack(s),"block_inverse":rc._packed(R),"retained":retained,
            "operator_norm":pack(1/(s+min([a]+vals))),
            "tail_norm":pack(1/(s+a+b*retained**p)),
            "rank_upper":n+retained}


def verify_resolvent(block,eigenvalues,basis,start,step,power,shift,retained,c):
    try:
        return _same(c,resolvent(block,eigenvalues,basis,start,step,power,shift,retained))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def compact_modulus(block,eigenvalues,basis,start,step,power,shift,epsilon):
    H,vals,B,norms,a,b,p=_data(block,eigenvalues,basis,start,step,power)
    s,e=map(rational,(shift,epsilon))
    if s<=0 or e<=0:
        raise ValueError("positive shift and tolerance required")
    N=_count(a,b,p,1/e-s)
    w=resolvent(block,eigenvalues,basis,start,step,power,s,N)
    return {"schema":"compact-resolvent-modulus/v1","epsilon":pack(e),"witness":w}


def verify_modulus(block,eigenvalues,basis,start,step,power,shift,epsilon,c):
    try:
        return _same(c,compact_modulus(block,eigenvalues,basis,start,step,power,shift,epsilon))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def heat_trace(block,eigenvalues,basis,start,step,power,time,retained,bits=32):
    """Enclose Tr(exp(-tH)) by positive modal sums and geometric tail.
    For j>=N, j^p >= N^p+(j-N), so tail <=
    exp(-t(a+b*N^p))/(1-exp(-tb)). The rational estimate
    1/(1-exp(-tb)) <= (1+tb)/(tb) avoids dividing by a rounded zero.
    """
    H,vals,B,norms,a,b,p=_data(block,eigenvalues,basis,start,step,power)
    t=rational(time)
    if t<=0 or type(retained) is not int or not 0<=retained<=100000:
        raise ValueError("positive time and retained count 0..100000 required")
    if type(bits) is not int or not 1<=bits<=256:
        raise ValueError("precision 1..256 required")
    g=Grid(bits)
    partial=g.box(0)
    for x in vals+[a+b*j**p for j in range(retained)]:
        partial=g.add(partial,g.exp(g.box(-t*x)))
    leading=g.exp(g.box(-t*(a+b*retained**p)))[1]
    tail=leading*(1+t*b)/(t*b)
    return {"schema":"block-heat-trace/v1","operator":_record(H,vals,B,norms,a,b,p),
            "time":pack(t),"retained":retained,"bits":bits,
            "partial":[pack(x) for x in partial],"tail_upper":pack(tail),
            "trace_interval":[pack(partial[0]),pack(partial[1]+tail)]}


def verify_heat_trace(block,eigenvalues,basis,start,step,power,time,retained,bits,c):
    try:
        return _same(c,heat_trace(block,eigenvalues,basis,start,step,power,time,retained,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
