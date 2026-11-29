"""Gauge-invariant Z2 transfer on an open spatial unit cube.

Temporal convolution projected onto Gauss-law invariant functions.
Spatial Wilson weight is positive diagonal. Transfer KD is self-adjoint
in the D-weighted inner product, similar to sqrt(D) K sqrt(D).
"""
from fractions import Fraction as Q
from mathos.research import rational_cohomology as rc
from mathos.research import cubical_z2_gauge as cg
from mathos.research.analytic_intervals import rational,pack
from mathos.research.operator_states import _psd
from mathos.research.quantum_transfer import _power
from mathos.research.polynomial_forms import _same


def _geometry():
    V,E,P=cg.geometry([1,1,1])
    ix={v:j for j,v in enumerate(V)}
    def end(v,i):
        return v[:i]+(v[i]+1,)+v[i+1:]
    # Choose a spanning tree by clearing the last nonzero coordinate.
    tree=[]
    for v in V[1:]:
        i=max(j for j,x in enumerate(v) if x)
        p=v[:i]+(v[i]-1,)+v[i+1:]
        tree.append(E.index((p,i)))
    chords=[j for j in range(len(E)) if j not in tree]
    boundary=[(1<<ix[v])^(1<<ix[end(v,i)]) for v,i in E]
    piv,_=cg._eliminate([boundary[j] for j in tree])
    cycles=[]
    for j in chords:
        w=cg._solve(piv,boundary[j])
        if w is None:
            raise ArithmeticError("tree does not span")
        cycles.append((1<<j)^sum(1<<e for k,e in enumerate(tree) if w>>k&1))
    C=cg._span(cycles)
    if len(C)!=32 or len(set(C))!=32:
        raise ArithmeticError("unexpected cube cycle dimension")
    for c in C:
        b=0
        for j,v in enumerate(boundary):
            if c>>j&1:
                b^=v
        if b:
            raise ArithmeticError("noninvariant character")
    # Each orbit is represented by signs on the five non-tree links.
    masks=[sum(1<<j for j,e in enumerate(chords) if p[3]>>e&1) for p in P]
    return C,masks,E,tree,chords


def _model(temporal_rate,spatial_rate):
    r,s=map(cg._rate,(temporal_rate,spatial_rate))
    C,masks,E,tree,chords=_geometry()
    N=len(C)
    eig=[r**c.bit_count() for c in C]
    convolution=[sum((-1)**((x&m).bit_count())*v for m,v in enumerate(eig))/N for x in range(N)]
    # Independently integrate temporal vertex signs (fix root).
    V,_,_=cg.geometry([1,1,1])
    ix={v:j for j,v in enumerate(V)}
    cuts=[]
    for g in range(1<<(len(V)-1)):
        mask=g<<1
        cuts.append(sum(1<<j for j,(v,i) in enumerate(E)
            if ((mask>>ix[v])^(mask>>ix[v[:i]+(v[i]+1,)+v[i+1:]]))&1))
    for x,k in enumerate(convolution):
        a=sum(1<<e for j,e in enumerate(chords) if x>>j&1)
        direct=sum((1-r)**((a^c).bit_count())*(1+r)**(len(E)-(a^c).bit_count()) for c in cuts)/(N*len(cuts))
        if k!=direct or k<=0:
            raise ArithmeticError("projected temporal kernel identity failed")
    K=rc.matrix(N,N,[[convolution[x^y] for y in range(N)] for x in range(N)])
    D=[]
    for x in range(N):
        w=Q(1)
        for m in masks:
            w*=1+s*(-1)**((x&m).bit_count())
        D.append(w)
    T=rc.matrix(N,N,[[v*D[j] for j,v in enumerate(row)] for row in K["entries"]])
    if sum(convolution)!=1 or min(D)<=0:
        raise ArithmeticError("invalid positive transfer")
    return r,s,C,K,D,T,min(convolution),max(convolution)


def transfer(temporal_rate,spatial_rate):
    r,s,C,K,D,T,kmin,kmax=_model(temporal_rate,spatial_rate)
    return {"schema":"z2-spatial-cube-transfer/v1","temporal_rate":pack(r),"spatial_rate":pack(s),
            "physical_dimension":len(C),"cycle_lengths":[c.bit_count() for c in C],
            "temporal_kernel":rc._packed(K),"spatial_weights":list(map(pack,D)),
            "weighted_transfer":rc._packed(T),"temporal_psd":_psd(K),
            "strictly_positive_spectrum":r>0,
            "excited_ratio_upper":pack(1-kmin/kmax),
            "scope":"finite spatial cube, arbitrary discrete time; Perron-normalized spectrum bound, not a continuum mass gap"}


def verify_transfer(temporal_rate,spatial_rate,c):
    try:
        return _same(c,transfer(temporal_rate,spatial_rate))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def decimate(temporal_rate,spatial_rate,block):
    if type(block) is not int or not 1<=block<=8:
        raise ValueError("time block 1..8 required")
    r,s,C,K,D,T,kmin,kmax=_model(temporal_rate,spatial_rate)
    B=rc._mul(_power(T,block-1),K)
    if B!=rc._transpose(B):
        raise ArithmeticError("blocked kernel symmetry failed")
    # B=K D K ... D K, integrating all interior time slices.
    # Multiplying the endpoint weight gives exactly T^block.
    if rc.matrix(len(C),len(C),[[v*D[j] for j,v in enumerate(row)] for row in B["entries"]])!=_power(T,block):
        raise ArithmeticError("time decimation mismatch")
    return {"schema":"z2-exact-time-decimation/v1","block":block,"kernel":rc._packed(B),
            "endpoint_weights":list(map(pack,D)),"reflection_psd":_psd(B),
            "excited_ratio_upper":pack((1-kmin/kmax)**block),
            "exact_transfer_power":True,"scope":"exact finite time marginal with unchanged spatial geometry"}


def verify_decimation(temporal_rate,spatial_rate,block,c):
    try:
        return _same(c,decimate(temporal_rate,spatial_rate,block))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def slab(rate,masks):
    """Two time slices, same spatial/temporal Wilson rate.

    Each mask denotes a character of the five chord signs on one
    slice. The reflected Gram is the full bilinear form for all
    linear combinations of the supplied characters.
    """
    r,s,C,K,D,T,_,_=_model(rate,rate)
    N=len(C)
    if (type(masks) is not list or not 1<=len(masks)<=32
            or any(type(m) is not int or not 0<=m<N for m in masks)):
        raise ValueError("1..32 physical character masks required")
    Z=sum(D[i]*K["entries"][i][j]*D[j] for i in range(N) for j in range(N))/N
    W=rc.matrix(N,len(masks),[[D[x]*(-1)**((x&m).bit_count()) for m in masks] for x in range(N)])
    G=rc._mul(rc._transpose(W),rc._mul(K,W))
    G=rc.matrix(len(masks),len(masks),[[v/(N*Z) for v in row] for row in G["entries"]])
    direct=cg._model([1,1,1,1],rate)[6]
    if Z!=direct:
        raise ArithmeticError("four-dimensional slab partition mismatch")
    return {"schema":"z2-four-dimensional-slab-reflection/v1","rate":pack(r),
            "character_masks":masks[:],"normalized_partition":pack(Z),
            "reflection_gram":rc._packed(G),"psd":_psd(G),
            "independent_surface_partition_match":True,
            "scope":"full two-slice reflection form for supplied gauge invariant characters"}


def verify_slab(rate,masks,c):
    try:
        return _same(c,slab(rate,masks))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
