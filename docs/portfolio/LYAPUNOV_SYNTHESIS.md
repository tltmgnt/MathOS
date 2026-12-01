# Global polynomial Lyapunov certificates (Ω-093)

This module complements the existing Navier–Stokes-specific SOS engines
with a separate interface for arbitrary autonomous rational polynomial
vector fields in the Ω-091 format, with an equilibrium at the origin.

A certificate supplies a polynomial V with V(0)=0 and two exact identities:

    V = sum_i x_i^2 + sum_j w_j p_j^2
    -Lie_F V = sum_k z_k q_k^2

All weights are strictly positive rationals; empty square lists denote
zero. Thus V is globally positive definite and radially unbounded,
and its derivative along real solutions is nonpositive. The fixed
lower bound is a choice of normalization and sufficient condition,
not a necessary condition for arbitrary Lyapunov functions.
The usual continuous-time Lyapunov theorem gives stability under
these hypotheses. Asymptotic stability does not follow from
non-increase alone (the zero field is a control).

## API

- certificate(field, polynomial, positivity, decay) binds the exact
  field digest and validates both identities and the equilibrium.
  Polynomials use the existing sparse rational format; each square is
  {"weight": "positive rational", "polynomial": encoded_polynomial}.
- verify(field, item, work_cap=...) replays the square expansions and
  the coordinate-wise Lie derivative independently of search.
- prove(memory, field, item, work_cap=..., check_cap=...) constructs
  two rational ring identity goals, admits and freshly replays their
  ordered conjunction with pinned Mathlib. The kernel checks the
  algebraic identities over Rat; weight positivity, the Python
  translator and the analytic Lyapunov theorem are not kernel-proved.

## Bounded synthesis

problem(field, monomials=None, max_weight=4) selects a finite roster
of nonconstant monomials including every coordinate (default:
coordinates only). LyapunovResearch(memory, problem) enumerates
V = sum_m w_m (x^m)^2 with integer weights in [1,max_weight].
Each step processes one tuple and computes -Lie_F V exactly.

The deterministic Gram attempt uses half-exponents of positive
even terms as a monomial basis, assigns other terms to the first
matching distinct pair, and performs exact rational PSD elimination.
The weighted-square decomposition must reproduce the target exactly
before acceptance. It is not a complete SOS solver; a different
Gram matrix or basis might succeed. Exhaustion is inconclusive
outside the specified finite template and chosen Gram assignment.
No inference of instability follows from search failure.

The checkpoint stores the tested count and first accepted certificate
atomically in SQLite. Deferred steps leave it unchanged. Single
trusted writer, checksums for accidental corruption, cooperative
work accounting (not hard memory, bit-size or time guarantees).

## Controls

- F=(-x-y^2,xy-y), V=x^2+y^2, -Lie_F V=2x^2+2y^2.
- F=(-x+3y,-y), weight search finds V=x^2+3y^2.
- F=-x^3, caller-selected higher-degree template yields V=x^2+x^4.
- Explicit cross-term positivity witness; zero field; finite exhaustion
  on positive linear growth; invalid equilibrium, tampering, restart,
  zero budget and quarantined kernel receipt.

Tests registered, execution pending. No formal trajectory theorem,
general polynomial SOS feasibility or unrestricted stability decision.
Next: strict dissipation and nonlinear stability certificate replay.
