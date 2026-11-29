"""Exact finite dependency-graph polymer benchmark, independent edge signs.

W_i=prod_(e incident i)(1+r xi_e). For any subset T,
E prod_(i in T) W_i=(1+r^2)^number_of_internal_edges(T).
Activities are E prod_(i in S)(W_i-1). This is a combinatorial
replay, not numerical integration of the continuum Wick weights.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def replay(vertices,edges,rate):
    r=rational(rate)
    if type(vertices) is not int or not 1<=vertices<=12 or not 0<=r<1 or type(edges) is not list:
        raise ValueError("1..12 vertices and rate in [0,1) required")
    N=1<<vertices
    E=[]
    adj=[0]*vertices
    for row in edges:
        if (type(row) is not list or len(row)!=2 or any(type(x) is not int for x in row)
                or not 0<=row[0]<row[1]<vertices):
            raise ValueError("canonical ordered edge required")
        i,j=row
        if adj[i]>>j&1:
            raise ValueError("duplicate edge")
        adj[i]|=1<<j
        adj[j]|=1<<i
        E.append((1<<i)|(1<<j))
    Z=[(1+r*r)**sum((s&e)==e for e in E) for s in range(N)]
    A=Z[:]
    # Mobius transform on the subset lattice.
    for i in range(vertices):
        for s in range(N):
            if s>>i&1:
                A[s]-=A[s^(1<<i)]
    def components(s):
        out=[]
        while s:
            a=s&-s
            frontier=a
            while frontier:
                b=frontier&-frontier
                frontier^=b
                nxt=adj[b.bit_length()-1]&s&~a
                a|=nxt
                frontier|=nxt
            out.append(a)
            s^=a
        return out
    P=[s for s in range(1,N) if len(components(s))==1]
    for s in range(1,N):
        v=Q(1)
        for a in components(s):
            v*=A[a]
        if v!=A[s]:
            raise ArithmeticError("dependency factorization failed")
    # Independent hard-core polymer recurrence, choose a root.
    B=[Q(1)]+[Q(0)]*(N-1)
    for s in range(1,N):
        root=s&-s
        v=B[s^root]
        for a in P:
            if a&root and a&s==a and A[a]:
                forbidden=a
                for i in range(vertices):
                    if a>>i&1:
                        forbidden|=adj[i]
                v+=A[a]*B[s&~forbidden]
        B[s]=v
        if v!=Z[s]:
            raise ArithmeticError("polymer partition mismatch")
    # Formal log of Z(t)=sum_S A(S)t^|S| through full degree.
    coeff=[sum((A[s] for s in range(N) if s.bit_count()==n),Q(0)) for n in range(vertices+1)]
    log=[Q(0)]*(vertices+1)
    for n in range(1,vertices+1):
        log[n]=coeff[n]-sum((k*log[k]*coeff[n-k]/n for k in range(1,n)),Q(0))
    return {"schema":"finite-dependency-polymer-replay/v1","vertices":vertices,
            "edges":edges,"rate":pack(r),"partition":pack(Z[-1]),
            "connected_activities":[[s,pack(A[s])] for s in P if A[s]],
            "partition_coefficients":list(map(pack,coeff)),
            "formal_log_coefficients":list(map(pack,log)),
            "all_subset_partitions_agree":True,
            "scope":"exact finite edge-sign dependency benchmark; not continuum activities"}


def verify_replay(vertices,edges,rate,c):
    try:
        return _same(c,replay(vertices,edges,rate))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
