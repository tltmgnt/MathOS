# Differential operator relations (Ω-092)

Given an autonomous rational polynomial vector field F and a nonzero
polynomial observable P, define D = Lie_F. Seek a nonzero constant-
coefficient operator A(T) in Q[T] such that A(D)P = 0.

The engine processes P, DP, D^2P, ... using exact rational column
elimination, retaining coefficient combinations. The first dependency
closes the cyclic span: applying D to the relation expresses every
subsequent derivative in the earlier span. For an untampered completed
search, independence of earlier columns implies the first dependency
has least possible order. This is a linear algebra argument, not a
machine-checked implementation refinement or a minimality certificate.

## Interface

- problem(field, observable) binds the Ω-091 vector field and a canonical
  nonzero rational polynomial (constants allowed).
- DifferentialRelationResearch(memory, problem).step(work_cap=...)
  processes one column with a renewable cooperative work allowance.
  A checksum-protected SQLite checkpoint persists the current iterate,
  elimination rows, order and optional final certificate atomically.
  A deferred step leaves the checkpoint unchanged.
- verify(problem, certificate, work_cap=...) independently recomputes
  iterates via coordinate partial derivatives, rather than the discovery
  monomial-column path. The operator uses the sparse univariate encoding
  with primitive integer coefficients and positive leading coefficient.
  Any valid annihilator is accepted, even if it is not minimal.
- prove(memory, problem, certificate, work_cap=..., check_cap=...)
  replays a universal rational ring equality of the weighted expanded
  iterates, retaining each summand. The kernel does not prove that the
  translator correctly implements differentiation, nor an analytic ODE
  theorem. Fresh replay is required; quarantined receipts are not trusted.

For a smooth real solution on its interval of existence, q(t)=P(x(t))
has q^(k)(t)=D^kP(x(t)) by repeated chain rule. Thus A(d/dt)q=0.
This mathematical interpretation is not a formal Lean trajectory proof.

## Controls

- F=(y,-x), P=x: (D^2+1)P=0.
- F=(1,3x^2), P=y: D^4P=0.
- F=x/2, P=x: (2D-1)P=0.
- Zero field or constant observable: DP=0.
- F=x^2, P=x: successive nonzero multiples of increasing monomials;
  the tested finite prefix remains open.
- Restart, zero budget, invalid normalization, wrong problem, tampering,
  nonminimal valid annihilator and quarantined kernel proof.

No guaranteed finite closure, general differential ideal elimination,
variable-coefficient relations, nonlinear differential equations in the
observable, or global trajectory theorem. Single trusted local writer;
checksums are not protection from malicious database modification.
Cooperative work limits are not hard memory/bit-size/time bounds.
Tests registered, execution pending. Next: Lyapunov certificate synthesis.
