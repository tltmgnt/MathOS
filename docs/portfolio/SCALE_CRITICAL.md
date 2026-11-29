# Scale-critical PDE analysis, harmonic analysis and singularity exclusion

## Audit and prerequisites

The repaired pinned workflow for PR #411 (46203638201) passed.
PR #413's ten-test Python step passed, but its Lean workflow
46203660300 failed on an unsolved identity-map normalization in
modal_energy_loss. The repair on #413 (c9dbc9acba28392a9d847ccb2d79e306e527b152)
adds id_eq simplification before ring normalization; this branch
is stacked on that repair. The new replay is required.
The targeted audit inspected the existing Navier-Stokes engine,
Fourier-time residual and Wiener contraction code, H1 continuation,
vorticity/enstrophy balances and TGA source fingerprints. The new
critical-space criterion is independent of the H1 and positive
Wiener-order criteria.

## 1. Fractional Fourier energy and sharp blocks

For mean-zero or arbitrary real solenoidal finite Fourier fields
on the 2*pi periodic three-torus, define the shell j>=0 by
2^j <= |k|_infinity < 2^(j+1); the mean is shell -1.
Let E_j be the squared Euclidean coefficient energy in each shell.
For nonzero modes, 2^j <= |k|_2 < 4*2^j. Therefore

    sum_j 2^j E_j <= ||u||_{homogeneous H^(1/2)}^2
                   <= 4 sum_j 2^j E_j.

The code also encloses |k|_2 at arbitrary specified binary
precision up to 256 bits with integer square root, then sums the
enclosed squared norm. The sharp-block homogeneous B^(1/2)_{2,infty}
squared quantity is max_j 2^j E_j. The mean is recorded separately.
This is a sharp-shell model of the spectral norm, not a construction
of smooth Littlewood-Paley multipliers or general Lp Besov estimates.

A cubic frequency cutoff N yields the exact omitted coefficient
energy and gradient energy, with (N+1)^2 E_tail <= D_tail.
A high tail fraction is a diagnostic, not proof of a singularity.

## 2. Exact frequency interactions and commutators

For solenoidal inputs, B(u,v)=P div(u tensor v) denotes the existing
projected advection, with the convention that u advects v.
Partition all ordered shell pairs into low-high, high-low and
comparable (gap at most one), including the mean shell. The three
convolutions sum to the full untruncated B. This is a finite
sharp-shell paraproduct analogue. For the shell indicator p_j(k),
the commutator P_j B(u,v)-B(u,P_j v) has pair multiplier
p_j(k)-p_j(q), k=p+q. The implementation independently replays
this formula and bounds its complex-entrywise l1 norm by the
sum of absolute pair contributions. No smooth-symbol commutator
regularity theorem is inferred.

## 3. Independent critical Fourier fixed point

For mean-zero periodic vector fields let

    X^s(u) = sum_{k!=0} |k|_1^s |u_k|_{complex entrywise l1}.

The exponent -1 is the scale-critical Fourier exponent for
three-dimensional NS under the corresponding whole-space Fourier
scaling; arbitrary dilations are not symmetries of the fixed torus.
Use the complete time-space norm

    ||u||_Y = sup_t X^-1(u(t)) + (nu/3) integral_0^infty X^1(u(t)) dt.

Here nu>0 and the space consists of solenoidal mean-zero fields,
continuous in X^-1 and integrable in X^1. The real Fourier symmetry
is preserved. The semigroup estimate |k|_2^2>=|k|_1^2/3 gives
||S(t)u0||_Y <= 2 X^-1(u0). The Duhamel operator for a mean-zero
source f has Y norm at most 2 integral X^-1(f), by Tonelli and
the same modal exponential integrals. The Leray projector has
entrywise l1 operator norm at most 4: its rank-one correction
has column sum |k|_1 |k_i|/|k|_2^2 <=3. Complex rational l1
is submultiplicative. Using divergence form and k!=0,

    X^-1(B(u,v)) <= 4 X^0(u) X^0(v).

Weighted Cauchy-Schwarz gives (X^0)^2 <= X^-1 X^1. Integrate
and apply time Cauchy-Schwarz. With a=nu/3, the product of the two
summands of the Y norm gives
||X^0(u)||_{L2_t} <= ||u||_Y/(2 sqrt(a)).
Consequently the bilinear Duhamel operator has norm <=
8/(4a)=6/nu times ||u||_Y ||v||_Y.
For M>=X^-1(u0), R>0, K=6/nu, check

    2 M + K R^2 <= R,   2 K R < 1.

Banach's fixed-point theorem gives a global mild solution in
this ball, with uniqueness within the ball. The heat and product
estimates apply to absolutely convergent coefficient sums; the
time-space construction follows by completeness, density and
the stated estimates. These arguments are mathematical
dependencies, not kernel-checked PDE construction. No global
smoothness claim for arbitrary X^-1 distributions is made.
Finite Fourier inputs are checked exactly, and a separately
supplied bound can be replayed conditionally. Failure is
inconclusive. The H^(1/2) energy enclosure is a different
norm; it is not substituted for X^-1 in this criterion.

## 4. Conditional continuation and localized energy

For each nonzero mode, solenoidal u obeys
u_k=i k cross omega_k/|k|_2^2. Hence
|k|_1 |u_k|_1 <=3 |omega_k|_1, by the cross-product triangle
inequality and |k|_1^2<=3|k|_2^2. The polynomial candidate
integral majorants follow by summing absolute coefficients
times T^(j+1)/(j+1). These do not establish a bound on an
actual solution. For a strong solution with finite integral
W of the actual X^0 vorticity norm, the enstrophy inequality

    E' <= 2 ||grad u||_infty E <= 6 X^0(omega) E

gives E(t)<=E(0) exp(6W) <= E(0) 2^ceil(12W).
Use the classical periodic H1 continuation theorem under its
actual solution hypotheses. This is a sufficient Fourier-Wiener
vorticity criterion, not the full BKM physical-space endpoint.

For a Fourier-time candidate, test the full residual equation
by its shell projection. The integrated shell energy difference
plus dissipation plus nonlinear transfer equals residual work.
Each quantity is computed by exact Parseval time-polynomial
pairings. No residual term is suppressed.

## 5. Assurance

Three engines, ten regression methods and seven scoped Lean
contracts are integrated into pinned Mathlib CI (Lean 4.14.0,
revision 4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84), with strict
warnings and axiom inspection rejecting sorryAx. Tests include
irrational norm enclosures, huge frequencies, shell crossings,
forged certificates, high-frequency small data, non-solenoidal
or non-real inputs, strict contraction boundaries and residual
work. The formal contracts check supporting scalar/ring
inequalities; they do not refine the continuum construction.

All seven TGA tracks receive scoped supporting evidence and
fingerprints without canonical promotions. Navier-Stokes gains
an independent critical Fourier sufficient criterion; Yang-Mills
gains supporting harmonic diagnostics only. The other tracks
receive indirect or optional infrastructure. General H^(1/2)
well-posedness proof refinement, smooth multiplier theory,
large-data singularity exclusion, gauge-invariant critical
estimates and the full Millennium problems remain open.

Run:

```sh
python -m unittest discover -s tests -p 'test_scale_critical.py' -v
# In pinned Mathlib checkout:
lake env lean -DwarningAsError=true /path/to/MathOS/formal/ScaleCritical.lean
```
