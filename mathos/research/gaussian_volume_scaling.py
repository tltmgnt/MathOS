"""Simultaneous volume/refinement covariance for band-limited real tests.

Unitary Fourier normalization on R^2. The torus period is 2*pi*L;
the physical orthonormal Fourier coefficients are L^-1 times the
continuum Fourier test values at p=k/L. Tests have tensor tent spectra.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _tent(x,R):
    return max(Q(0),1-abs(x)/R)


def covariance(mu,L,N,radii,stencil=0):
    u,c=map(rational,(mu,stencil))
    if not Q(1,16)<=u<=64 or not 0<=c<=4:
        raise ValueError("positive bounded mass squared and stencil required")
    if (type(L) is not int or not 1<=L<=64 or type(N) is not int or not 3<=N<=1000001 or N%2!=1
            or type(radii) is not list or not 1<=len(radii)<=8
            or any(type(r) is not int or not 1<=r<=4 for r in radii)):
        raise ValueError("bounded integer period scale, odd lattice size, 1..8 tent radii in 1..4 required")
    R=max(radii)
    if 2*R*L>=N or R*L>64:
        raise ValueError("resolve the entire test band and keep quadrature radius <=64")
    # Exact continuum-symbol torus sum. The lattice symbol error is
    # bounded separately without evaluating every trigonometric term.
    p=[Q(k,L) for k in range(-R*L,R*L+1)]
    f=[[ _tent(x,r) for x in p] for r in radii]
    n=len(p)
    rows=[]
    for i,r in enumerate(radii):
        row=[]
        for j,s in enumerate(radii):
            B=min(r,s)
            v=sum((f[i][x]*f[j][x]*f[i][y]*f[j][y]/(u+p[x]**2+p[y]**2)
                   for x in range(n) for y in range(n) if f[i][x]*f[j][x]*f[i][y]*f[j][y]),Q(0))/L**2
            # On each aligned cell, each 1D tent product has
            # |h|<=1, |h'|<=2, |h''|<=2. For resolvent:
            # |g'|<=2B/u^2, |g''|<=2/u^2+8B^2/u^3.
            # Product second derivative <=2/u+(8B+2)/u^2+8B^2/u^3.
            D=2/u+(8*B+2)/u**2+8*B*B/u**3
            volume=Q(4*B*B)*D/(6*L*L)
            # Tensor trapezoid: sum of weights of product support <=4B^2.
            mesh=4*B*B*4*(Q(1,12)+c)*(Q(8*L,N))**2
            row.append({"torus_covariance":pack(v),"volume_error_upper":pack(volume),
                        "mesh_error_upper":pack(mesh),"combined_error_upper":pack(volume+mesh),
                        "continuum_covariance_interval":list(map(pack,(max(Q(0),v-volume),v+volume))),
                        "lattice_covariance_interval":list(map(pack,(max(Q(0),v-mesh),v+mesh)))})
        rows.append(row)
    return {"schema":"gaussian-joint-volume-mesh/v1","mass_squared":pack(u),
            "period_scale":L,"sites_per_axis":N,"test_radii":radii[:],"stencil":pack(c),
            "covariance_entries":rows,"fourier_normalization":"unitary R2; physical L2 torus coefficients L^-1",
            "scope":"fixed finite family of band-limited real tests; joint limit L->infinity and L/N->0"}


def verify_covariance(mu,L,N,radii,stencil,c):
    try:
        return _same(c,covariance(mu,L,N,radii,stencil))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
