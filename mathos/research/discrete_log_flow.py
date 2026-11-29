"""Conservative rational graph discretization of logarithmic diffusion.

The symmetric flux 2(v-u)/(v+u) approximates log(v)-log(u).
This is a discrete nonlinear flow, not a certified continuum integrator.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def evolve(initial,step,diffusivity,steps):
    if type(initial) is not list or not 3<=len(initial)<=64 or type(steps) is not int or not 0<=steps<=8:
        raise ValueError("cycle size 3..64 and steps 0..8 required")
    u=list(map(rational,initial))
    h,D=map(rational,(step,diffusivity))
    m,M=min(u),max(u)
    if m<=0 or h<=0 or D<=0 or 4*h*D>m:
        raise ValueError("positive states and CFL bound 4*h*D<=min(initial) required")
    n=len(u)
    mean=sum(u)/n
    rate=1-16*h*D/(M*n*n)
    def energy(v):
        return sum((x-mean)**2 for x in v)/n
    E=energy(u)
    rows=[{"state":list(map(pack,u)),"variance":pack(E)}]
    for _ in range(steps):
        # Each undirected edge is counted once in the cyclic orientation.
        flux=[2*(u[(j+1)%n]-u[j])/(u[(j+1)%n]+u[j]) for j in range(n)]
        edge=sum((u[(j+1)%n]-u[j])**2 for j in range(n))/n
        v=[u[j]+h*D*(flux[j]-flux[(j-1)%n]) for j in range(n)]
        En=energy(v)
        if min(v)<min(u) or max(v)>max(u) or sum(v)!=sum(u):
            raise ArithmeticError("discrete maximum principle or conservation failed")
        if En>E-h*D*edge/M or En>rate*E:
            raise ArithmeticError("discrete dissipation failed")
        rows.append({"state":list(map(pack,v)),"variance":pack(En),
                     "previous_edge_energy":pack(edge),"dissipation":pack(E-En)})
        u,E=v,En
    return {"schema":"rational-log-diffusion-cycle/v1","mean":pack(mean),
            "step":pack(h),"diffusivity":pack(D),"steps":steps,
            "cfl_upper":pack(m/(4*D)),"variance_contraction_factor":pack(rate),
            "trajectory":rows,"continuum_error_certified":False}


def verify_evolution(initial,step,diffusivity,steps,c):
    try:
        return _same(c,evolve(initial,step,diffusivity,steps))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
