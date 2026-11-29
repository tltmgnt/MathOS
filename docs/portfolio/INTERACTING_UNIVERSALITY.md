# Interacting lattice continuum scaling on the fixed two-torus

## Scope and prerequisite audit

This milestone extends PR #481 at 9e4a47db0972e14a00a8b1de12a17c58c0641ef9.
The nine spatial continuum Python regressions passed on that commit
in pinned run 46312199637 at initial audit; final Lean replay and
TOPO were still running. The new result concerns scalar Phi^4_2
on the normalized period-2pi torus, not a spatial infinite-volume
limit or non-Abelian gauge theory.

## 1. Actual lattice action and variance counterterms

For odd N, use the periodic N by N lattice with normalized counting
measure and physical spacing a=2*pi/N. Couple all real Fourier
coordinates to independent standard normals on a common probability
space. The resolved covariance coefficients are

    b_N(k) = 1/(mu + sum_i [d_a(k_i)+c*a^2*d_a(k_i)^2]),
    d_a(p)=4*sin(a*p/2)^2/a^2, 0<=c<=4.

The continuum covariance is b(k)=1/(mu+|k|^2). The preceding
spatial milestone proves b_N(k)<=4/(mu+|k|^2) and
|b_N(k)-b(k)|<=256*(1/12+c)/N^2 on resolved frequencies.
The lattice interaction is the actual local average

    V_N=N^-2 sum_x H4(phi_N(x),v_N),
    v_N=sum_k b_N(k),
    H4(x,v)=x^4-6*v*x^2+3*v^2.

The variance is computed for each actual stencil, not copied
from the continuum Fourier projection. In particular

    H4(x,v)=H4(x,w)+6*(w-v)*(x^2-w)+3*(w-v)^2.

This exact identity gives the finite change in quadratic and
constant counterterms if one uses a different variance w.
It is a normal-ordering identity, not a determination of the
interacting physical mass. The explicit interval routine sums
covariances with independent sine enclosures for N<=17.

For degree d<=4, Wick pairing gives the variance of the lattice
average as d! times the zero coefficient of the d-fold cyclic
convolution on (Z/NZ)^2. The ordinary integral of the spectrally
interpolated field has instead the ordinary zero coefficient on
Z^2. The difference is the sum over nonzero multiples of N
in each coordinate (including sectors with one coordinate zero).
Every coefficient is nonnegative. The code computes the ordinary
convolution and its alias sum, independently computes the cyclic
convolution, and intersects the two total variance intervals.
The finite moment calculation is capped at N<=9. A quartic
alias contribution is strictly positive already for N=3, while
degree two has no alias term on the resolved odd lattice.

## 2. Uniform chaos estimates including aliasing

Let K=2^k and N>=2^(2k+3) be odd, so 4K<N. Use the full lattice
Gaussian field and its projection to |j|_infinity<=K on the
same probability space. On the finite group, with normalized
counting measure, discrete Hausdorff-Young bounds the covariance
L4 norm by the ell^(4/3) norm of its coefficients. The shell
estimates of the distributional Wick milestone and b_N<=4b
give a uniform bound

    A=4*(max(1,mu^-2)+24),
    ||C_N||_4 <= A,
    ||C_N-C_(N,K)||_4 <=96*(5/6)^k.

The same bounds hold for the continuum covariance and its
square projections, by ordinary Hausdorff-Young. For a nested
Gaussian projection the cross covariance is the smaller one.
The difference of d-th powers and Holder give

    E|V_N^d - V_(N,K)^d|^2 <= D*(5/6)^k,
    D=d! d A^(d-1) 96,

where V^d denotes the constant-test integrated degree-d Wick
polynomial. This calculation is on the finite group and does
not drop aliases. The low-frequency polynomial has degree at
most four, so 4K<N makes its discrete average exactly the
ordinary integral, including the constant Wick terms.

Compare that integral to the continuum low-frequency interaction
on the common Gaussian coordinates. Their cross covariance
coefficients are sqrt(b_N(j)*b(j)), between the two coefficients.
All three covariance L4 norms are <=A. Each difference from
the cross covariance has pointwise absolute bound
(2K+1)^2 * 256*(1/12+c)/N^2
<=36*(1/12+c)*2^(-2k). The Wick pairing formula and Holder
therefore bound the low-mode difference variance by B*2^(-2k),
where B=2 d! d A^(d-1) 36*(1/12+c).
Finally compare the continuum low-frequency Wick integral
to its established L2 limit using the continuum tail estimate.
Taking square roots, using (5/6)<=(11/12)^2 and the triangle
inequality gives

    ||V_N^d - V^d||_2 <= M*(11/12)^k,
    M=2 max(1,D)+max(1,B).

The separate free-field common-coupling bound from #481, with
the same K,N and low/high mode split, implies

    ||phi_N-phi||_(L2(Omega;H^-1)) <= F*2^(-k),
    F=20+36*(1/12+c).

The constants deliberately overestimate the square roots.
The analytic estimates are independent of finite arithmetic
caps and hold for both stencils. No spatial reflection property
of the corrected stencil is needed or claimed.

## 3. Uniform lattice Nelson integrability

The renormalized potential is not uniformly bounded below
pointwise in the cutoff. The Wick identity gives H4(x,v)>=-6v^2.
For arbitrary lattice size, if N<=4*2^k, the full variance
is bounded by mu^-1+32*(k+3) using b_N<=4b and the shell count.
If N>4*2^k, use the projection to K=2^k; its variance also
obeys this bound. Set U_k=12*(mu^-1+32*(k+3))^2.
The small field interaction is bounded below by -U_k/2.
For a larger lattice, the high-mode chaos estimate above
does not need the stronger N>=2^(2k+3) condition: the nested
discrete projection suffices. The same argument covers
continuum square cutoffs and their limit.

With C=max(1,D) at degree four, Gaussian hypercontractivity
at p=2k^3 bounds the probability of V_N<-U_k by

    [2(p-1)^2 C (11/12)^k / U_k]^p.

As in the prior Nelson argument the majorant
8 C k^6 (11/12)^k decreases for k>=80. Search until it is at
most 1/2. For all k>=K this gives the uniform bound 2^(-2k^3).
For any supplied exponent l>=0 increase K so that
K>=24*l*(mu^-1+160)^2; then l U_(k+1)<=k^3/2.
Splitting the negative tail into consecutive thresholds yields

    E exp(l max(0,-V_N)) <= exp(l U_K)+1.

Fatou gives the same inequality for the common continuum
interaction. This is uniform in N and c in [0,4] at fixed
mass and volume. Classical Gaussian hypercontractivity and
Fourier inequalities are dependencies, not mechanized here.

## 4. Interacting universality and Schwinger tests

For lambda>=0 let W_N=exp(-lambda V_N), W=exp(-lambda V).
All interactions have mean zero, so Jensen gives Z_N,Z>=1.
With E=lambda U_K obtained from the uniform estimate at
2lambda, both weight L2 norms are <=2 exp(E). The mean-value
inequality for the exponential and Cauchy-Schwarz imply

    ||W_N-W||_1 <=4 lambda M exp(E-k/12).

Normalizing gives total variation at most the unnormalized
L1 error for densities on the common Gaussian coordinates.
The projected field laws need not converge in total variation
because their supports are finite dimensional. For tests
bounded by one and 1-Lipschitz in H^-1, splitting the density
error and common-coupling field error gives instead

    |E_N f(phi_N)-E f(phi)| <=
        (8 lambda M+2F) exp(E-k/12).

A sufficient k for tolerance e is ceil(12*(E+P/e)), with
P the displayed prefactor, using exp(-s)<=1/(1+s).
This proves the two represented local lattice actions converge
to the same fixed-volume continuum Phi^4_2 measure constructed
by Wick cutoff removal. The moduli can be astronomically
conservative; the code reports symbolic exponents and mesh
conditions rather than attempting those lattice sizes.

For a fixed degree d<=8 product of orthonormal real Fourier
coordinates, take k large enough to resolve every frequency.
The reference polynomial L2 norm is bounded by
H=(2d)! max(1,mu^-1)^d by Gaussian Holder. Telescoping the
products in the common coupling bounds their L2 difference
by J*2^-k, J=d H max(1,256*(1/12+c)), using
(sqrt(b_N)-sqrt(b))^2<=|b_N-b|. For the weights use the
uniform exponential bound at 4lambda, with E=lambda U_K.
Hypercontractivity at p=4 gives ||V_N-V||_4 <=9M*(11/12)^k.
Holder therefore gives the unnormalized weight L2 difference
<=36 lambda M exp(E-k/12). The normalization difference
is bounded using the weight L1 estimate and Z_N,Z>=1.
In particular the normalized density L2 error is bounded
by 108 lambda M exp(2E-k/12). Pairing with the polynomial
by Cauchy-Schwarz, and separately comparing the polynomial
on the two fields, yields the sufficient Schwinger bound

    (2J+108 lambda M H) exp(2E-k/12).

The empty product is exactly one. The implementation evaluates
a sufficient dyadic level for the specified maximum frequency
and degree. These are finite-family Fourier Schwinger tests,
not general growing-volume or relativistic Schwinger functions.

## Verification and remaining gaps

Three modules, nine regression methods and six supporting Lean
contracts are integrated into the pinned Mathlib workflow with
strict warnings and sorryAx rejection. Lean addresses elementary
Wick changes, positivity, integer alias exclusion, power and
normalization arithmetic, not the analytic dependencies above.
All seven TGA tracks retain zero canonical promotions. New
CI must be checked. Infinite-volume interacting scaling,
volume-uniform estimates, physical mass renormalization,
non-Abelian extension and a four-dimensional Yang-Mills
mass gap remain open. No Millennium Prize proof is claimed.

Run:
    python -m unittest discover -s tests -p 'test_interacting_universality.py' -v
