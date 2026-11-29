# Weak-coupling heat kernels, multiscale refinement and continuum universality benchmarks

## Audit

PR #418 passed all eleven workflows, including pinned Mathlib.
PR #420 Python passed but Lean replay 46206685908 failed on the
absolute-value lexer token |* in covariance_product. PR #422
Python passed in 46207665065, but replay stopped at the same
prerequisite. The repair on #420 (38b5e0a03cc2851e2731295bf3d7113c6e67d04c)
adds spacing and an explicit ring identity; it was incorporated
into #422 (114abfb1623843820cc1ab21bcb914afe9297da6) before this
branch was created. Updated replays are required. The audit
examined the previous compact character and planar gauge
engines, strong-coupling estimates and the interval arithmetic.

## 1. Compact heat kernel

Use normalized Haar probability on SU(2) or SU(3), with the
heat generator normalized so the multiplier at an irreducible
representation pi is exp(-t C_pi). For SU(2) twice-spin j,

    C_j=j(j+2)/4, d_j=j+1.

For SU(3) highest weight (p,q),

    C_(p,q)=(p^2+pq+q^2+3p+3q)/3,
    d_(p,q)=(p+1)(q+1)(p+q+2)/2.

Classical Peter-Weyl decomposition and the compact-group heat
kernel theorem give a positive normalized central density

    K_t(g)=sum_pi d_pi exp(-t C_pi) chi_pi(g).

The convolution semigroup has spectral multiplicities d_pi^2.
The code encloses sector multipliers with outward-rounded
rational exponential intervals and checks compatible enclosures
of products and combined heat time. Exact semigroup composition
follows from the exponential identity, not from interval overlap
alone. The positivity and normalization of the full heat kernel
are classical dependencies; finite truncations are not asserted
to be positive densities.

For shell l=j or l=p+q, C_pi>=l^2/4. The dimension bound
d_pi<=(l+1)^3 and the number of labels <=l+1 give the
common majorant (l+1)^7 exp(-t*l^2/4) for the shell sum
of d_pi^2 exp(-t C_pi). It bounds both heat trace and the
uniform character-series error since |chi_pi|<=d_pi.
Retaining shells l<N, the ratio of successive omitted
majorant terms is at most

    q=((N+2)/(N+1))^7 / (1+t*(2N+1)/4)

by exp(x)>=1+x. If q<1, the tail is bounded by

    (N+1)^7 exp(-t*N^2/4)/(1-q).

The engine computes the partial sum and upper bound exactly
with dyadic interval exponentials, and returns inconclusive
when q>=1. Retained shells are capped at 1000 and precision
at 256 bits; cost can be large for small heat times, especially
for SU(3). No optimal asymptotic heat-trace estimate is claimed.

For the normalized fundamental trace defect D=1-Re tr(U)/n,
unitarity implies D>=0. Its expectation under K_t is
1-exp(-t C_f)<=t C_f. Markov's inequality bounds the
probability of D>=epsilon by min(1,t C_f/epsilon). This
quantifies weak concentration at the group identity (the
defect vanishes only there), not tightness of a 4D field.

## 2. Planar scaling beyond the character-envelope obstruction

On an open planar rectangular lattice use a product of
central plaquette heat kernels relative to normalized link
Haar measure. The tree-gauge argument from the previous
milestone gives independent plaquette coordinates and
partition function one. Assign heat time kappa*a to a cell
of physical area a, kappa>0. A rectangular loop of N cells
with area A=N*a then satisfies

    E[chi_pi(W)/d_pi]=exp(-kappa*C_pi*A).

This follows by centrality and character convolution. Divide
each cell into b^2 equal cells: total heat time is unchanged
and the convolution of the finer plaquette kernels equals
the coarse kernel. The code checks the exact interval
invariance for the loop expectation. This is consistency of
the planar heat-kernel block law, not a general four-dimensional
continuum field construction. The string tension in this
model is kappa*C_pi, finite and nonzero for a nontrivial
representation. The per-cell rate approaches one, unlike
the fixed polynomial character envelope B<1. There is no
contradiction with the earlier obstruction, whose assumptions
the heat kernel does not satisfy in the small-time regime.

For a different supplied central probability law, suppose
its real multiplier r_pi(a) is in [0,1] and differs from
exp(-kappa*C_pi*a) by at most L*a^2. Telescoping gives

    |r_pi(a)^N-exp(-kappa*C_pi*A)| <= N*L*a^2 = L*A*a.

The checker conservatively verifies the local inequality by
bounding both endpoint differences against an outward-rounded
interval for the exponential. It records the conditional
global sector error only on success. A supplied scalar
multiplier is not a certificate of a probability law;
nor is one sector enough to prove full-measure universality.
No such stronger claim is made.

Separately, the compact-group stationary Markov heat
semigroup on L2(Haar) with step h has eigenvalues
exp(-kappa*h*C_pi), so its logarithmic Hamiltonian
has energies kappa*C_pi independent of h. The first
positive Casimir is 3/4 for SU(2), multiplicity 4,
and 4/3 for SU(3), multiplicity 18 (fundamental and dual).
These minima follow directly from the displayed formulas
for nonnegative integer weights. This is a uniform physical
gap of a group-valued quantum-mechanical/Markov model, not
the physical Yang-Mills transfer gap in four spacetime dimensions.

## 3. One-loop benchmark and scale flow

Let x=g^2 and s be logarithmic energy scale. For a supplied
positive coefficient b, the one-loop model is

    dx/ds=-b*x^2, x(0)=x0>0,
    x(s)=x0/(1+b*x0*s),
    1/x(s)=1/x0+b*s.

The engine checks exact rational scale steps with positive
denominator and rejects any step crossing the infrared pole.
Composition adds scale increments, as the inverse variable
is affine. For a requested tolerance e>0, choosing

    s=max(0,(1/e-1/x0)/b)+1

ensures x(s)<e, an explicit ultraviolet decay modulus.
The coefficient is an input, not derived from the gauge
action. This is only the supplied one-loop ODE; it does
not verify asymptotic freedom of an actual interacting
measure, higher-loop error, infrared control or a
nonperturbative renormalization flow.

## 4. Verification and remaining obligations

Three engines, eleven regression methods and seven scoped
Lean contracts are integrated into pinned Lean 4.14.0 and
Mathlib 4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84,
strict warnings and sorryAx rejection. Tests cover
Casimirs, trace tail convergence, interval consistency,
coarse/fine refinement, false sector universality,
gap scope, infrared pole and rational UV modulus.
Lean contracts verify supporting Casimir inequalities,
exponential semigroup, area cancellation, affine inverse
flow, UV bound and exponential defect. They do not
refine the Python or establish general heat kernel theory.

The seven-track TGA overlay and source fingerprints preserve
canonical proof states. Yang-Mills gains scoped compact-group
weak-coupling benchmarks; other tracks gain only indirect
or optional infrastructure. General four-dimensional
nonperturbative RG estimates, continuum measure tightness,
nontrivial OS reconstruction, universality and a uniform
interacting physical mass gap remain open. No Millennium
Prize solution is claimed.

Run:

```sh
python -m unittest discover -s tests -p 'test_weak_coupling.py' -v
# In the pinned Mathlib checkout:
lake env lean -DwarningAsError=true /path/to/MathOS/formal/HeatKernelScaling.lean
```
