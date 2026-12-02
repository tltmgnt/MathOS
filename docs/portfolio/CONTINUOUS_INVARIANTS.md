# Continuous-time polynomial first integrals (Ω-091)

For an autonomous rational polynomial vector field F, seek nonconstant
polynomials P satisfying the universal identity

    L_F P = sum_i (partial_i P) F_i = 0.

By the chain rule, P is constant on each differentiable real solution
on its interval of existence. This is not an existence, global continuation,
integrability, stability, or trajectory-computation theorem.

## API and evidence

Use mathos.research.continuous_invariants.vector_field with the existing
canonical sparse rational term encoding. The distinct vector-field
schema cannot be passed as a discrete polynomial map. The public
lie_derivative returns a canonical sparse polynomial. Candidates use
continuous-first-integral/v1 and bind the exact vector field digest.

ContinuousInvariantResearch(memory, field) processes nonconstant monomials
in graded lexicographic order, one column per step(work_cap=...). Its
columns are L_F(x^alpha). Gaussian elimination tracks each linear
combination, emitting primitive integer representatives of dependencies.
At a completed finite prefix the emitted relations span the kernel on
that prefix modulo constants (linear algebra argument, not a formally
verified implementation theorem). Products of previously found integrals
may be emitted; no algebraic independence or finite generating set claim.

The search cursor and candidates commit atomically in a separate SQLite
namespace. A deferred step does not advance the cursor. Work accounting
is cooperative, not a hard bound on memory, coefficient bit size, or wall
time. Checkpoint checksums detect accidental changes, not malicious writes.
One trusted local writer; historical candidate records require replay.

verify(field, item, work_cap=...) differentiates the supplied polynomial
coordinate by coordinate and multiplies by the field; it never trusts
elimination state. prove(memory, field, item, work_cap=..., check_cap=...)
builds an unexpanded rational ring identity with the partial derivative
polynomials and field components, then admits and freshly replays the
existing pinned Mathlib rational_ring goal. The kernel claim is an
algebraic identity over Rat, not a Lean theorem about differentiability,
real trajectories, or the correctness of the Python derivative translator.

## Regression cases

- Oscillator F=(y,-x): P=x^2+y^2.
- Nonlinear F=(1,3x^2): P=x^3-y.
- Rational oscillator F=(y/2,-2x): P=4x^2+y^2.
- Constant drift F=(1): no nonconstant first integral found in the
  tested finite prefix; zero field: x is immediately invariant.
- Restart, zero work, malformed or mismatched certificates, altered
  polynomials and quarantined kernel receipts.

No configured degree ceiling or decision procedure for absence at all
degrees. No local execution or kernel verification asserted in this PR.
Next: Ω-092, differential algebra and iterated derivation relations.
