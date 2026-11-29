# Periodic singular multipliers and nonlocal pressure

This milestone extends polynomial local pressure decomposition to
nonlocal periodic Fourier pressure reconstruction, exact L2/Sobolev
multiplier bounds, high-frequency localization commutators and pressure
error bounds on certified continuum paths.

## Double Riesz transforms

On the period-2*pi torus, take the Riesz convention R_i with symbol
i*k_i/|k|_2 for nonzero integer k and zero at the mean. The double
transform M_ij=R_i R_j has exact rational symbol

    m_ij(k) = -k_i*k_j/|k|_2^2,  k != 0,
    m_ij(0) = 0.

The input scalar representation is a list of rows with integer
frequency k, nonnegative time degree j and Gaussian rational
coefficient a=[real,imaginary]. Conjugate symmetry is required.
The squared Sobolev norm uses normalized spatial measure and
weight (1+|k|_2^2)^s. The checker integrates time monomials exactly,
including all same-frequency cross terms. Since |m_ij|<=1,
the transform contracts L2 and all H^s spaces, by Parseval and
density; the code checks represented polynomials for arbitrary
requested nonnegative integer s. It does not evaluate individual
irrational single-Riesz symbols or certify a numerical Lp
Calderon-Zygmund constant for p != 2.

```python
from mathos.research import navier_stokes_nonlocal_pressure as p
f = [{"k":[k,2*k,0],"j":0,"a":[1,0]} for k in (-1,1)]
c = p.multiplier(f,0,1,1,[0,2,1000])
assert p.verify_multiplier(f,0,1,1,[0,2,1000],c)
```

## Zero-mean periodic pressure

For divergence-free velocity v, form the complete Fourier-time
tensor convolution F_ij=v_i*v_j, with no truncation before applying
the pressure operator:

    p = sum_ij R_i R_j F_ij.

Then Delta p=-div div F and the mean pressure vanishes.
The checker reconstructs the unprojected nonlinear momentum
residual (including grad p) and compares every coefficient with
the Leray-projected residual from the existing engine. This checks
the sign, full support and compatibility of the reconstruction.
For each nonzero frequency the tensor-to-scalar functional is
contraction with the rank-one matrix -k*k^T/|k|_2^2, whose
Frobenius norm equals one. Cauchy-Schwarz and Parseval give

    ||p||_{H^s}^2 <= sum_ij ||F_ij||_{H^s}^2.

In particular, at s=0, ||p||_2 <= ||v||_4^2. The time-integrated
squared inequality is verified exactly for represented fields.
The bound is valid on the corresponding infinite Hilbert spaces,
not just sampled modes. A local momentum residual may be nonzero;
pressure reconstruction is not a claim of exact solution.

```python
u = [{"k":[k,0,0],"j":0,"u":[[0,0],[1,0],[0,0]]}
     for k in (-1,1)]
w = p.pressure(u,1,1,[0,2])
assert p.verify_pressure(u,1,1,[0,2],w)
```

## Nonlocal localization error

For a static real periodic trigonometric polynomial chi and a
scalar field f supported outside the cube |k|_infinity<=N, the
commutator M(chi*f)-chi*(Mf) has symbol difference m(k+h)-m(k)
on each shifted input k. Here products of functions are Fourier
convolutions. For nonzero k and k+h, normalized frequency vectors
satisfy

    |(k+h)/|k+h| - k/|k|| <= 2 |h|/|k|.

Telescoping two unit-vector coordinate factors then bounds the
absolute double-symbol difference by 4|h|/|k|. If k+h=0 the
difference is at most one and the same bound holds. Since
|k|>=N+1, Minkowski's inequality for shifted L2 coefficient
sequences yields

    ||[M_ij,chi] f||_2 <=
       (4/(N+1)) sum_h |h|_1 (|Re chi_h|+|Im chi_h|) ||f||_2.

The same estimate holds in the time-integrated L2 norm.
The checker computes the entire signed commutator convolution,
including output at the zero mode, and compares the exact
integrated squared norm to the squared rational majorant.
The estimate extends by density to high-supported L2 input for
the represented cutoff, and shows quantitative high-frequency
localization error. The cutoff is a periodic polynomial, not a
compactly supported Euclidean cutoff. General rough-coefficient
commutators and singular-integral localization in R^3 are not
implemented.

```python
K = 10**80
f = [{"k":[k,0,0],"j":0,"a":[1,0]} for k in (-K,K)]
chi = [{"k":[0,k,0],"j":0,"a":[1,0]} for k in (-1,1)]
w = p.commutator(f,chi,0,0,1,K-1)
assert p.verify_commutator(f,chi,0,0,1,K-1,w)
```

## Pressure uncertainty along certified solutions

For a robust continuation slab of Wiener order s>=0, both the
actual mild velocity and the polynomial candidate have Wiener
norm at most U, and their difference is at most e. The
inhomogeneous weights are submultiplicative. In the component
complex-l1 norm, the tensor convolution and double multipliers
therefore give

    ||p(u)-p(v)||_s <= 2 U e.

The reconstructed pressure is in the fixed zero-mean gauge.
This bound applies to the full infinite Fourier pressure,
including modes outside the nominal support. The certificate
replays the continuation chain, reconstructs each successful
slab's nominal pressure, and sums T*(2 U e)^2 to bound the
normalized spacetime squared L2 pressure error. Failed slabs
contribute nothing; no inference is made beyond the checked
prefix. This estimate also supplies a uniform pressure supremum
bound on each slab through absolute Fourier summability.
It is not a general suitable-weak-solution comparison estimate
or an automatic application of a local epsilon criterion.

## Assurance and limitations

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_nonlocal_pressure.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSNonlocalPressure.lean
```

Five regression cases include cross-mode pressure, exact
time integration, high frequency 10^80, Sobolev order 1000,
zero-mode commutator leakage, successful continuation prefixes,
invalid inputs and tampering. Five scoped Lean contracts cover
symbol bounds, arbitrary finite weighted multiplier energies,
Poisson inversion, product telescoping and scalar quadratic
error. They do not fully formalize Parseval, the commutator
estimate, Riesz theory, or the continuum pressure argument.
New CI must confirm execution. No fixed application-level
frequency, degree, order or cutoff ceiling is imposed; sparse
convolution, integer bit growth and finite resources remain.

General Lp Calderon-Zygmund estimates with authenticated
constants, Euclidean pressure localization, weak pressure
compactness, and nonlinear epsilon-regularity iteration remain
outstanding. No Millennium Prize solution is claimed.
