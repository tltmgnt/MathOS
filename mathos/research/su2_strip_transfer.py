"""Two-plaquette SU(2) strip spin channels and transfer form.

Tree gauge identifies the two plaquette holonomies with independent
Haar quaternions A,B. The shared-link fundamental pair splits into
singlet and spin one. The supplied five-dimensional invariant space
is a spectral subspace of temporal convolution, not assumed invariant
under spatial multiplication.
"""
from fractions import Fraction as Q
from mathos.research import rational_cohomology as rc
from mathos.research import compact_haar_characters as hc
from mathos.research import su2_haar_network as hn
from mathos.research.operator_states import _psd
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _plus(A,B,s=1):
    C=A.copy()
    for k,c in B.items():
        hn._put(C,k,s*c)
    return C


def _expect(A):
    value=Q(0)
    for k,c in A.items():
        x=[k.count(i) for i in range(4)]
        y=[k.count(i) for i in range(4,8)]
        value+=c*hn.moment(x)*hn.moment(y)
    return value


def transfer(temporal_fundamental,temporal_adjoint,spatial_coefficient):
    a,b,s=map(rational,(temporal_fundamental,temporal_adjoint,spatial_coefficient))
    if min(a,b,s)<0 or 2*a+3*b>=1 or 2*s>=1:
        raise ValueError("strict positive character envelopes required")
    # Temporal density 1+a chi_1+b chi_2, alpha=a/2, beta=b/3.
    rows=[[i,c] for i,c in ((1,a),(2,b)) if c]
    density=hc.density(2,rows)
    alpha,beta=a/2,b/3
    one={():Q(1)}
    P={(0,):Q(2)}
    Qp={(4,):Q(2)}
    R={(i,i+4):Q(2 if i==0 else -2) for i in range(4)}
    X=hn._multiply(P,Qp)
    S=_plus(X,R,Q(-1,2))
    F=[one,P,Qp,R,S]
    G=rc.matrix(5,5,[[_expect(hn._multiply(f,g)) for g in F] for f in F])
    norms=[Q(1),Q(1),Q(1),Q(1),Q(3,4)]
    if G!=rc.matrix(5,5,[[norms[i]*int(i==j) for j in range(5)] for i in range(5)]):
        raise ArithmeticError("recoupled channels not orthogonal")
    D=hn._multiply(_plus(one,P,s),_plus(one,Qp,s))
    M=rc.matrix(5,5,[[_expect(hn._multiply(D,hn._multiply(f,g))) for g in F] for f in F])
    rates=[Q(1),alpha**4,alpha**4,alpha**6,alpha**6*beta]
    H=rc.matrix(5,5,[[rates[i]*rates[j]*v for j,v in enumerate(row)] for i,row in enumerate(M["entries"])])
    # D_min G <= M <= D_max G, so all compressed forms PSD.
    low,high=(1-2*s)**2,(1+2*s)**2
    def diff(A,B,x,y):
        return rc.matrix(5,5,[[x*u+y*v for u,v in zip(p,q)] for p,q in zip(A["entries"],B["entries"])])
    proof=[_psd(A) for A in (M,H,diff(M,G,1,-low),diff(G,M,high,-1))]
    # On the full physical strip, nontrivial representation support
    # has no valence-one vertices. At least four links carry labels.
    # K^(1/2) D K^(1/2) has top >= <1,D1>=1 and second <= Dmax*q^4.
    q=max(alpha,beta)
    bound=high*q**4
    return {"schema":"su2-strip-recoupled-transfer/v1","temporal_density":density,
            "spatial_coefficient":pack(s),"basis":["vacuum","left_trace","right_trace","outer_trace","shared_spin_one"],
            "basis_gram":rc._packed(G),"temporal_eigenvalues":list(map(pack,rates)),
            "spatial_form":rc._packed(M),"sandwiched_transfer_form":rc._packed(H),
            "positive_form_witnesses":proof,"spatial_weight_bounds":list(map(pack,(low,high))),
            "full_strip_excited_ratio_upper":pack(min(Q(1),bound)),
            "full_strip_gap_strict":bound<1,"compressed_span_invariant_under_spatial_weight":False,
            "scope":"finite spatial strip, finite-character temporal convolution and exact restricted transfer forms, not continuum mass gap"}


def verify_transfer(temporal_fundamental,temporal_adjoint,spatial_coefficient,c):
    try:
        return _same(c,transfer(temporal_fundamental,temporal_adjoint,spatial_coefficient))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
