# Concentration compactness, critical regularity and nonlinear continuum limits

## Audit and prerequisites

PR #404's repaired pinned workflow 46201283802 passed. The repaired
#407 pinned workflow 46202268843 and #408 workflow 46202275231 were
running at branch creation. #408's eleven-test Python step and full
pinned Lean workflow have since passed, including the prerequisite
#407 geometry declarations.
This branch is stacked on #408. The targeted audit inspected
singularity_models.py (explicit geometric energy scaling),
periodic_sobolev.py (periodic finite-rank compactness and product
bounds), step_measure.py (finite interval integration),
navier_stokes_continuum.py (local Wiener contraction and Galerkin
rate), and topological_gaps.py. These do not establish general
concentration compactness or actual PDE critical regularity.

## 1. Explicit concentration alternatives and defect measures

For mass M>0 and radius r>0, the tight family is uniform on
[-r/n,r/n], the vanishing family uniform on [-nr,nr], and the
dichotomy family consists of two uniform half-mass intervals of
radius r centered at +/- (n+1)r. For a fixed radius R the concentration
function sup_x mu([x-R,x+R]) equals M min(1,Rn/r) for the tight
family and M min(1,R/(nr)) for the vanishing family. For dichotomy
and r<=R<nr it equals M/2: the two supports are 2nr apart and one
ball cannot meet both. This illustrates the three alternatives for
explicit sequences; it is not the general Lions extraction theorem.

A finite sum of positive uniform measures on [a-r/n,a+r/n]
converges to the sum of corresponding atoms at a. For a test with
Lipschitz constant L, the exact mean displacement yields an error
<= L sum(m*r)/(2n). Coincident atoms are merged; overlapping
intervals are allowed because measures, not amplitudes, are added.
Mass is conserved. The checker reconstructs all coefficients.

The sequence u_n=n 1_[0,1/n^2] has L2 norm 1 and L1 norm 1/n.
For every L2 test v, Cauchy-Schwarz bounds its pairing by
||v 1_[0,1/n^2]||_2, which tends to zero by absolute continuity
of the integral. Thus u_n converges weakly but not strongly in L2;
its squared measures converge to delta_0 with unit-Lipschitz
test error <=1/(2n^2). This explicit defect prevents a naive
weak-to-nonlinear limit transfer.

## 2. Critical Sobolev profiles and bubbles

On R^4 use f(x)=(1-x^2)^2 for |x|<=1 and zero otherwise.
The C1 compactly supported profile is

    u_s(x)=a/s prod_i f((x_i-c_i)/s).

Exact rational integration gives

    ||u_s||_2^2 = a^2 s^2 (integral f^2)^4,
    ||u_s||_4^4 = a^4 (integral f^4)^4,
    ||grad u_s||_2^2 = 4 a^2 (integral (f')^2)(integral f^2)^3.

The last two norms are scale-invariant, while L2 tends to zero.
The checker tests the nonsharp Sobolev bound
||u||_4 <= (3/2)||grad u||_2. Its mathematical dependency is
the classical W^{1,1}(R^4) inequality
||v||_{4/3} <= prod_i ||partial_i v||_1^{1/4}, obtained by
the fundamental theorem of calculus and the integral
Loomis-Whitney inequality. Apply it to v=|u|^3, then
Cauchy-Schwarz gives
||u||_4^3 <= 3||u||_4^2 prod_i ||partial_i u||_2^{1/4}.
AM-GM bounds the product by ||grad u||_2/2; the zero-norm case
is immediate. This gives the stated constant, independently
of the numerical examples. The general analytic argument is
not a new Lean proof.

For multiple translated profiles the engine checks pairwise
disjoint support interiors before adding gradient and L4 energies.
For each nonnegative energy measure the support lies in a cube
of radius s, so the Lipschitz error of replacing it by its
corresponding point mass is bounded by L*s*mass. Arbitrary amplitudes
are supported; no discrete quantization of energy is implied.
Cumulative centered cube energy is computed by polynomial
integration on [-min(1,R/s),min(1,R/s)]. The annular difference
is nonnegative, but this is only positivity of energy measure,
not a PDE scale-normalized monotonicity theorem.

## 3. Conditional nonlinear continuum limits

For integers 1<=p<q, if integral |w|^q <= M, splitting into
|w|<=K and |w|>K gives

    integral_A |w|^p <= K^p measure(A) + M/K^(q-p).

On a finite measure domain of measure V, apply this to w=u-v.
If measure{|w|>eta}<=delta, then

    ||u-v||_p^p <= V eta^p + K^p delta + M/K^(q-p).

The modulus chooses rational eta=e/(4 max(1,V)),
K=max(1,eta,4M/e^p), and delta=e^p/(4K^p).
Each contribution is at most e^p/4, so the sum is strictly
less than e^p. This yields a conditional quantitative Vitali
argument for finite measure domains. The checker does not infer
convergence in measure or uniform moment bounds from samples.
If u_n converges in measure and a uniform higher moment bound
on the difference holds, this gives strong Lp convergence.

For real functions with both Lp norms <=B and difference Lp
norm <=e, factorization and generalized Holder give
||u^p-v^p||_1 <= p B^(p-1)e for integer p>=1.
The p=2 case is a quadratic nonlinear limit. This is useful
only after the actual hypotheses are proved for the PDE family.

The smallness gate checks E/r^exponent < threshold for a supplied
energy and normalization. It explicitly returns regularity_certified
false. A real epsilon-regularity conclusion requires an independent
theorem, its exact PDE/solution-class assumptions, and domain and
boundary conditions. No guessed threshold is promoted.

## 4. Assurance and TGA

Three new engines, ten regression methods and seven separate Lean
contracts are added. Tests exercise fixed-mass alternatives,
overlapping atomic measures, forged defects, high indices, critical
scale invariance, disjoint/overlapping supports, cumulative energy,
uniform integrability, strict tolerances and rejection of a forged
regularity claim. Lean contracts check scalar truncation, budgets,
factorization, critical scaling, annular positivity and error
addition. CI uses the existing Lean 4.14.0 / Mathlib revision
4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 with warnings-as-errors
and axiom reporting rejecting sorryAx.

```sh
python -m unittest discover -s tests -p 'test_critical_limits.py' -v
# in pinned Mathlib checkout
lake env lean -DwarningAsError=true /path/to/MathOS/formal/CriticalLimits.lean
```

The seven-track overlay links the new sources without changing
canonical proof states. Navier-Stokes gains conditional strong
and nonlinear limits; Yang-Mills gains critical profile and
concentration benchmarks; Poincare gains loss-of-compactness
distinctions. Hodge, BSD, Riemann and P vs NP gain indirect
or exploratory support only. General profile extraction,
energy quantization for solutions, epsilon-regularity, PDE
monotonicity formulas, actual continuum reconstruction,
arithmetic comparisons and full formal refinement remain open.
No new Millennium Prize solution is claimed.
