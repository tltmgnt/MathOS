# Spatial Fourier shell RG and conditional counterterm control

## Scope

This milestone adds a genuinely correlated finite-graph Gaussian convolution
of bounded periodic weights, not a physical Wilsonian spatial rescaling.
It uses a support-weighted Fourier activity norm and its anchored variant;
neither is the general polymer norm for local unbounded Wick interactions.
The separate nonlinear recursion is conditional. No Millennium claim is promoted.

## Exact spatial shells

On a finite site set of size N let
W(x)=1+f(x), f(x)=sum_{k!=0} a_k exp(i k.x), k in Z^N,
with finite support in frequency space, real a_k=a_{-k}.
For w>=1 put ||f||_w=sum_k |a_k| w^|supp(k)| and require eta=||f||_w<1.
Then W>=1-eta>0, W is real and even and its torus mean is one.

A shell has covariance C=diag(d_i)+sum_(ij) v_ij (e_i+e_j)(e_i+e_j)^T,
d_i,v_ij>=0. It can be realized by independent standard normals per site
and per edge, hence is positive semidefinite. Edges may be chosen local;
the engine does not require a lattice embedding or an ultraviolet scaling.
For independent shells, convolution P_C W(x)=E W(x+Z_C) multiplies
a_k by exp(-k^T C k/2). Composition adds covariance matrices exactly,
including singular covariances. The energy is
sum_i d_i k_i^2+sum_(ij) v_ij(k_i+k_j)^2.
The rational exponent is enclosed by Grid.exp, evaluated from cumulative
energy rather than feeding numerical errors into successive convolutions.

## Polymer-support activity norm and contraction

Group all frequencies by their exact nonempty support X. This is an
unambiguous finite collection of Fourier activities. The anchored norm
is max_i sum_(k: i in supp(k)) |a_k| w^|supp(k)|. For cumulative floor
D=sum_shell min_i d_i, k^T C_total k>=D |supp(k)|. Thus the global
and anchored norms contract by at most exp(-D/2); restriction to
supports of cardinality >=p contracts by exp(-p D/2).
These bounds do not depend on the site count, but the assumed global
smallness eta<1 may fail in extensive systems. Anchored smallness
alone is not a justification for the following log estimate.

There is no support mixing in the linear weight map. The exact
effective interaction V=-log(P_C W) does mix supports. Because
supp(k+l) is contained in supp(k) union supp(l), the weighted Fourier
l1 norm is submultiplicative (include the constant with weight 1).
The power series -log(1+f) converges absolutely in this Banach algebra.
For a post-shell bound h<1,
||V+f||_w <= sum_(n>=2) h^n/n <= h^2/[2(1-h)].
The norm of all newly generated support components absent from the
linear term is bounded by the same number. This includes an induced
vacuum term if it is not subtracted. It also controls the anchored
norm of this nonlinear remainder by the global norm. Normalization at
x=0 changes only the constant, but the logged action in the norm
statement is not normalized at x=0. A pointwise large-field quadratic
regulator is not available for a periodic bounded weight; positivity
and ||V||_infinity<=-log(1-h) are the relevant global controls here.
The high-support sector is a frequency-support classification, NOT
the physical RG irrelevant eigenspace. No contraction of the full
nonlinear spatial polymer map is derived.

## Running coefficients

For any real direction u, put F(t)=P_C W(t u). Evenness gives F'(0)=0.
Let M_j=sum_k a_k exp(-k^T C k/2)(k.u)^j for j=2,4.
Then the directional squared-mass coefficient of V is V''(0)=M_2/F(0),
and its quartic coefficient is V''''(0)/24 =
[3(M_2/F(0))^2-M_4/F(0)]/24.
Both are exact derivative identities and are enclosed using rational
interval arithmetic with F(0)>=1-h>0. They need not be positive and
are not a physical mass gap or full local relevant-sector projection.

## Conditional nonlinear trajectory

Suppose some separately established spatial RG map satisfies
|e'|<=A|e|+B z+u and z'<=q z+K(|e|+z)^2+v,
where e is a mass error, z a remainder norm, coefficients and sources
are nonnegative and q<1. The engine propagates these exact rational
majorants and stops if the supplied budgets are exceeded.
A rectangle |e|<=E,z<=Z is invariant at a step when
A E+B Z+u<=E and q Z+K(E+Z)^2+v<=Z.
These conditions establish finite-depth control, or induction for an
infinite sequence if verified uniformly for all scales. They do not
construct the physical nonlinear map or tune a relevant direction.

For an affine mass response m_phys=A m_bare+c, A>0 and c in [lo,hi],
the set of possible exact bare tunings for target m is
[(m-hi)/A,(m-lo)/A]. The midpoint tuning guarantees physical error
at most (hi-lo)/2 for every correction in that interval. This is
conditional on the affine response and correction enclosure.

## Non-Abelian single-loop benchmark

For SU(2), a single closed loop holonomy transforms by conjugation.
Let W(g)=1+sum_(n>=1) a_n chi_n(g)/(n+1), where chi_n is the character
of highest weight n. The normalized character has absolute value <=1.
The heat semigroup with Casimir normalization n(n+2) preserves class
functions and multiplies coefficients by exp(-t n(n+2)); successive
times add. The weighted norm sum |a_n| w^n contracts by exp(-3t).
The normalized-character product decomposes into normalized characters
with nonnegative dimension weights summing to 1, with highest weight
<=n+m (Clebsch-Gordan). Consequently the same submultiplicative
log-remainder bound applies. This is a conjugation-invariant single-loop
calculation, not gauge-covariant spatial link blocking or a non-Abelian
beta-function derivation. It does not establish a Yang-Mills gap.

## Verification boundaries

Python replay certifies finite rational calculations and interval
enclosures. Lean contracts verify scalar energy and exponential
identities, support damping, rectangle invariance arithmetic and
midpoint error. Gaussian characteristic functions, weighted Banach
algebra logarithms, character products and heat spectral facts are
classical dependencies, not end-to-end Lean theorems here.
Spatial rescaling with locality control, extensive polymer norms and
contraction, unbounded-field regulators, field-theory Borel summability,
and continuum counterterm trajectories remain separate obligations.
