# Proof-producing real-root isolation and root-existence decisions

The previous KERNEL_ALGEBRAIC milestone translates individual Sturm
recurrence and endpoint sign obligations. This implementation takes
a different, independently checkable route to the actual root-cover
theorem: use Sturm isolation as a discovery procedure and prove the
proposed cover by polynomial identities, strict Bernstein sign
certificates, divided differences and Mathlib's intermediate value
theorem. The generated proof does not assume a Sturm count.

## Exact root sets, including repeated roots

For any nonzero rational univariate polynomial f, compute a monic
squarefree part u. Supply polynomial factors q,r and a positive
integer m for the two identities

    f = u q,       u^m = f r.

The translator checks the identities and generates independent ring
proofs. Over the reals these imply f(x)=0 iff u(x)=0, including repeated
roots. This is a proof of root-set equivalence, not a formal statement
of the complete squarefree factorization theorem. The zero polynomial
is rejected because its root set is the whole line, not a finite cover.

## Strict signs on bounded boxes and rays

On a rational box with lower endpoints l and upper endpoints r,
convert the signed polynomial to the tensor Bernstein basis. For
one coordinate t=(x-l)/(r-l), a polynomial of degree d has the
representation sum_i b_i binom(d,i) t^i (1-t)^(d-i). The tensor
version applies this conversion in every coordinate. The coefficients
are computed exactly using binomial coefficients after shifting to
the lower corner.

If all coefficients b_i are positive, choose the rational margin
m0= min_i b_i/2 and produce the identity

    sign * f(x) = m0 + sum_i w_i prod_j
                    (x_j-l_j)^i_j (r_j-x_j)^(d_j-i_j),

where w_i are nonnegative rational weights. The generated Lean
proof checks the identity by ring, the weights by norm_num, and
nonnegativity of every factor by the box hypotheses. This yields
a strict sign with no numerical approximation. The representation
works in one or two variables for the root-cover application.

For the two unbounded rays x <= -B and x >= B, substitute
x = -(B+t) or x = B+t respectively, t >= 0. Increase B until
the signed shifted polynomial has a strictly positive constant
term and all other coefficients are nonnegative. The leading
term dominates each shifted coefficient for sufficiently large
B. The generated proof uses nonnegative powers and a positive
constant margin. This also gives a direct proof that no roots lie
outside the finite cover, without relying on a formal Cauchy bound.

## Independent certification of the root cover

Sturm isolation proposes ordered disjoint rational open intervals.
Refine until each interval has opposite nonzero endpoint signs
and a strict sign certificate for the two-variable divided difference

    D(x,y) = (u(y)-u(x))/(y-x)

extended polynomially to x=y. At a simple root alpha,
D(alpha,alpha)=u'(alpha) is nonzero. By continuity, a sufficiently
small isolating box has a fixed strict sign and eventually positive
Bernstein coefficients for that signed polynomial. This discovery
argument is mathematical background; the kernel only admits the
explicit finite inequalities it actually checks.

The generated theorem proves:
* Every real root of the original f is in one of the listed open
  intervals.
* Each interval contains a real root of f.
* Any two roots in the same interval coincide.

For coverage, subdivide each compact gap between intervals until
strict Bernstein signs are certified on all closed pieces. Singleton
gaps have directly checked nonzero values. Since each gap has no
root, sufficiently small pieces admit the signed Bernstein bound.
The generated proof uses finite ordered case splits, rational
endpoint inequalities, and the two certified unbounded rays.

For existence, prove continuity of the explicitly rendered
polynomial, check the endpoint signs by norm_num, and apply
the intermediate value theorem. The strict signs exclude both
endpoints. For uniqueness, prove the divided difference identity
u(y)-u(x)=(y-x)D(x,y) by ring. Two distinct roots in the same
interval would force D(x,y)=0, contradicting its strict sign.
Transfer both claims to the original f by the two factor identities.
The disjoint cover and unique existence per interval characterize
the distinct root count, without formalizing a separate cardinality
statement or general Sturm variation theorem.

## Admission and replay

```python
from remetheon.memory import kernel_root_cover as k
from remetheon.memory.theorem_memory import TheoremMemory

f = [{"powers":[4],"coefficient":"1"},
     {"powers":[2],"coefficient":"-4"},
     {"powers":[0],"coefficient":"4"}]
c = k.discover(f,bits=5)
memory = TheoremMemory("research.sqlite",
                       mathlib_root="/trusted/mathlib4")
rid = k.admit(memory,c)
assert memory.replay(rid)["evidence"]["status"] == "kernel_checked"
decision_id = k.admit(memory,c,decision=True)
memory.close()
```

The first exact UMIR goal is a conjunction of root coverage and
unique-existence statements for the supplied rational intervals.
The optional decision goal is either exists x : Real, f(x)=0,
or its negation when the cover is empty. The generated proof
derives the decision from the checked cover. These are exact
closed propositions, not domain replay flags.

The reviewed root_cover recipe requires the pinned Mathlib profile.
It binds the certificate to the independently reconstructed exact
goal, validates finite witness data, and generates only typed
rational expressions and fixed proof combinators. No caller-supplied
Lean source is executed. Existing theorem-memory identity,
portable export/import, environment validation and transitive
axiom auditing apply. Failed, unavailable or deferred verification
does not admit a theorem. Existing CAD evidence remains domain
replayed, not kernel checked.

## Verification and boundaries

```sh
python -m unittest discover -s tests -p 'test_kernel_root_cover.py' -v
MATHOS_MATHLIB_ROOT=/trusted/mathlib4 python -m unittest discover -s tests -p 'test_kernel_root_cover.py' -v
```

Five ordinary tests cover exact Bernstein identities, repeated
irrational roots, rootless and constant polynomials, tampering,
wrong goal binding and deferred admission. One actual-kernel
integration test exercises a repeated-root cover, both truth
values of root existence and portable replay. CI runs the suite
before and after pinned Mathlib setup. The generated proofs have
not yet been confirmed by CI; no local Lean execution is claimed.

There is no fixed application-level degree, root-count, precision,
gap subdivision or factor-power ceiling. Discovery and proof
generation consume finite computational resources; Lean elaboration
and tactic budgets remain constraints. A failure to generate or
check a certificate does not refute the proposed mathematical
statement. This is an independently checked alternative to formal
Sturm counting, not a general formalization of Sturm's theorem.
General univariate Boolean sign formulas, recursive CAD truth
translation, full proof-term composition and arbitrary-data
Navier-Stokes regularity remain outstanding. No Millennium Prize
solution is claimed.
