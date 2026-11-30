# Multiscale effective actions and running mass control

## Scope and exact transforms

Two separate benchmarks extend QUARTIC_BOREL_DENSE.md. They are finite
coordinate marginalization of convex Wick-quartic actions and scalar
Gaussian shell integration. Neither is a spatial Wilsonian continuum RG
construction. All reported intervals use exact rational endpoints.

### 1. Coordinate marginalization

For a real symmetric precision J, nonnegative site couplings l_i and Wick
variances v_i, let U(x)=x^T J x/2 + sum_i l_i (x_i^4-6 v_i x_i^2).
Constants are irrelevant. Its Hessian dominates H=J-diag(12 l_i v_i).
The code requires the exact sufficient Gershgorin margin
m=min_i(H_ii-sum_{j!=i}|H_ij|)>0, hence H >= m I.

Partition H into retained block A, off-diagonal B and eliminated D>0.
The matrix H-diag(A-B D^{-1} B^T,0) is positive semidefinite
(by completing the square). Thus U(x,y)-x^T(A-B D^{-1}B^T)x/2
is jointly convex. Prékopa's theorem implies the negative log marginal
dominates the same quadratic in the sense of convexity. The Schur
complement is at least m I: its quadratic form is the minimum over y of
(x,y)^T H (x,y), at least m |x|^2. Fubini/Tonelli justify repeated exact
marginalization, and every stage inherits the same margin, independent
of the number of sites removed. The engine carries the full Schur
matrix, including generated off-diagonal entries; no quartic projection
is made. Different orders with the same retained set have the same
final matrix (successive minimization of a positive quadratic).

The action is invariant under simultaneous sign reversal, and each
marginal inherits this symmetry. Its normalized action is at least
m |x|^2/2. The Brascamp-Lieb variance inequality, applied after any
linear tilt (which preserves curvature), bounds the second derivative
of the coordinate log moment-generating function by 1/m. Centering by
symmetry and applying Chernoff yields P(|X_i|>=R)<=2 exp(-m R^2/2).
This is coordinatewise, not a dimension-independent bound on the
maximum of all coordinates; use a union bound when needed.
A family with common input margin m enjoys these same estimates at all
finite elimination depths. This does not give locality or decay of
the generated many-body interaction.

### 2. Gaussian shell composition and running coefficients

Write U_0(x)=a x^2/2+l x^4 with a>0, l>=0 (a is the mass after
any Wick quadratic subtraction). The j-th map is
T_(s,r) U(x)=-log E exp(-U(r x+sqrt(s) G)), subtracting its value
at x=0, where G is standard normal, s>=0, r>0.
If previous cumulative dilation and variance are A,S then new
A'=A r, S'=S+A^2 s. Independence of Gaussian shells and cancellation
of the normalization constants prove the exact composition formula:
U_j(x)=-log E exp(-U_0(A_j x+sqrt(S_j) G))+constant.
For S>0, rewrite the convolution using the tilted density
exp(-rho y^2/2-l y^4+h y), rho=a+1/S, h=A x/S.
It is rho-strongly convex under every real tilt.

Let K(h) be the log normalization of the tilted density. Differentiation
under the integral (Gaussian domination on compact h sets) gives
U_j(x)=A^2 x^2/(2 S)-K(A x/S)+K(0).
Then U_j''(x)=A^2/S-A^2 Var_h(Y)/S^2 >= A^2 a/(1+a S)
by Brascamp-Lieb. The running squared mass is U_j''(0);
the running quartic coefficient is U_j''''(0)/24, not the fourth
derivative itself. At zero, symmetry gives
m_j=A^2(1/S-E Y^2/S^2), c_j=-A^4(E Y^4-3(E Y^2)^2)/(24 S^4).
The pure Gaussian and zero shell cases are evaluated exactly.

For positive coupling, positive shell variance gives a genuinely
nonpolynomial effective potential: integration over a fixed compact
y interval bounds U_j above by O(x^2), ruling out even polynomial
degrees >=4. If U_j were quadratic, Gaussian Fourier deconvolution
of the integrable exp(-U_0) would imply the original normalized
density was Gaussian, contradicting l>0.

### 3. Certified quadrature and remainder

The zero-tilt moments are ratios of integrals over y>=0; symmetry
cancels the factor two. For a cell [u,v], monotonicity of
w(y)=exp(-rho y^2/2-l y^4) bounds y^k w(y) between u^k w(v)
and v^k w(u). Grid.exp supplies outward rational exponential bounds.
The tail is dominated by T_k=int_L^infinity y^k exp(-rho y^2/2)dy.
T_0<=exp(-rho L^2/2)/(rho L); integration by parts gives
T_k=L^(k-1)exp(-rho L^2/2)/rho+(k-1)T_(k-2)/rho for even k>=2.
Interval division requires a strictly positive denominator lower bound.
No numerical integration oracle is assumed.

For any tilt h, centered Y has log MGF <= t^2/(2 rho), by the same
tilted variance argument. The centered moments satisfy mu_2<=1/rho,
mu_4<=16/rho^2, mu_6<=96/rho^3 by tail integration; Cauchy-Schwarz
gives mu_3^2<=mu_2 mu_4. The sixth cumulant identity is
kappa_6=mu_6-15 mu_4 mu_2-10 mu_3^2+30 mu_2^3,
so |kappa_6|<=526/rho^3 uniformly in h.
Taylor's theorem at zero, using evenness, gives
sup_{|x|<=R}|U_j(x)-m_j x^2/2-c_j x^4|
<=526 A^6 R^6/(720 S^6 rho^3).
The remainder is relative to the actual coefficients; choosing interval
midpoints adds half the mass interval width times R^2/2 and half the
quartic interval width times R^4. The bound may be very loose near
S=0; at exactly S=0 the quartic polynomial is exact.
The global quadratic lower bound is a separate large-field regulator,
not a globally small Taylor remainder. Over a family of shell sequences,
if S_j<=S_max and A_j>=A_min>0 then the margin is at least
A_min^2 a/(1+a S_max). The code reports the minimum over the supplied
finite stages including the initial action. No claim of a uniform
positive margin for arbitrary infinite schedules.

### 4. Engineering scaling and continuum diagnostics

For even no-derivative degree k at the Gaussian fixed point, classical
dimension d gives scaling b^(d-k(d-2)/2). Relevant/marginal/irrelevant
classifications are canonical power counting only, not spectral
information about a non-Gaussian fixed point. The scalar convolution
map does not implement the spatial volume rescaling of this formula.
The vacuum term k=0 is removed by normalization in the scalar map.

For a constant lattice mode the local Wick action at zero has curvature
a_bare-12 l v. To maintain a target strict margin m>0 the input must
satisfy a_bare>=m+12 l v. A diverging v with fixed positive l and bounded
a_bare rules out this global convexity method. This diagnostic is not
a nonexistence claim or a construction of a running bare counterterm
trajectory.

Non-Abelian extension would need compact group integration, gauge
covariance of the blocking map, compatible gauge fixing or a gauge
invariant formulation, control of induced Wilson-loop interactions
and a scale-uniform regulator in the presence of gauge zero modes.
The scalar Euclidean Hessian and Gaussian convolution arguments cannot
be transferred to those spaces without new theorems. Neither
asymptotic freedom nor a physical Yang-Mills mass gap is certified.

## Verification and limitations

The Python certificates replay exact rational calculations; Lean
contracts cover scalar Schur margin, Gaussian composition algebra,
curvature positivity, normalized sixth-cumulant arithmetic and
counterterm arithmetic. Prékopa, Brascamp-Lieb, differentiation,
Gaussian independence, Fourier deconvolution and Taylor's theorem are
classical analytic dependencies not formalized end-to-end here.
The tests include Gaussian identities, order invariance, tamper
rejection, quadrature against Gaussian moments, scaling and failure
cases. No canonical Millennium claim is promoted. Spatial covariance
shells, multiscale polymer norms, interacting RG contraction,
field-theory Borel summability and continuum construction remain open.
