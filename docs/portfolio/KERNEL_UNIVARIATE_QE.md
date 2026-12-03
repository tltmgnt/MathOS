# Proof-producing univariate quantifier elimination

Extends KERNEL_ROOT_COVER.md to closed single-real-variable
sentences whose quantifier-free body is a disjunction of conjunctions
of rational polynomial sign atoms, including strict inequalities,
equalities and disequalities. Both existential and universal
quantifiers and both truth values are supported by the proof generator.

## Evidence construction

Construct the squarefree union U of all nonzero input polynomials.
The Sturm engine proposes a sign table and the independently checked
Bernstein root-cover generator supplies a complete real-root cover
for U. Refine isolating intervals until the extra sign evidence below
is available. No fixed refinement or polynomial-degree ceiling is
introduced.

For each nonzero input polynomial f construct U^m = f q for a
positive integer m and rational polynomial q. The generated ring
proof ensures that every real zero of f is a zero of U. For each
isolated root of U:
* If f has a nonzero sign, a strict Bernstein certificate on its
  entire isolating interval proves that sign.
* If f vanishes, provide g = gcd(f,U), U = g h, and f = g k.
  Certify that h has a strict nonzero sign on the isolating interval.
  At the root of U the two ring identities force f to vanish.
* The identically zero polynomial is handled directly.

The sign table is independently replayed as domain evidence, but
the generated Lean proof additionally proves the necessary signs and
does not trust the Sturm variation theorem or the computed truth flag.

## Signs on open sectors

The verified root-cover proof provides one unique root in each
ordered interval and excludes every other root. Their order follows
from rational endpoint bounds. A sector is the open interval between
successive roots or an unbounded end interval. For each sector the
generator proves U is nonzero throughout, using coverage and
uniqueness. The power-factor identities imply that each nonzero
input polynomial is nonzero there too.

For a rational sample inside the sector, norm_num checks its sign.
A local lemma proves that the sign of a continuous function cannot
change on a segment with no zero, using the intermediate value
theorem in either order. Thus each actual input polynomial has
the claimed sign at every point of the sector. This applies to
unbounded sectors as well, since the segment from the sample to
any individual real point is bounded.

## Exact quantified decisions

The generated goal uses the original rational polynomials and
Boolean formula, not a proposition merely stating that an algorithm
returned true. Every DNF clause and atom is proved or refuted from
the verified signs. The four outcomes are:
* True existential: provide a rational sample or unique algebraic root.
* False universal: provide a counterexample of the same kind.
* True universal: split the real line at the ordered roots and prove
  the formula on each root and open sector.
* False existential: use the same exhaustive split to refute every
  possible witness.

The graph uses explicit Real arithmetic, Nat exponents and the
existing closed UMIR forall/exists and Boolean constructors.
An empty conjunction is true; an empty disjunction is false.
Constant and identically zero polynomials are supported.

```python
from remetheon.memory import kernel_univariate_qe as k
from remetheon.memory.theorem_memory import TheoremMemory
f = [{"powers":[2],"coefficient":"1"},
     {"powers":[0],"coefficient":"-2"}]
x = [{"powers":[1],"coefficient":"1"}]
c = k.discover([f,x], [[[0,"="],[1,">"]]], "exists", bits=5)
memory = TheoremMemory("theorems.sqlite",mathlib_root="/trusted/mathlib4")
rid = k.admit(memory,c)
assert memory.replay(rid)["evidence"]["status"] == "kernel_checked"
memory.close()
```

The example generates a proof obligation for a positive real square
root of two. The reviewed univariate_qe recipe reconstructs the
exact graph and generated proof from data, reuses pinned Mathlib
verification and transitive axiom auditing, and supports portable
theorem-memory replay. It accepts no caller-supplied Lean text.
An unavailable, deferred or rejected check does not admit a theorem.

## Verification and limitations

Four ordinary regression methods cover all four quantifier/truth
outcomes, repeated/shared roots, strict sign conditions, empty and
constant formulas, tampering, exact goal binding and deferred
admission. An actual-kernel integration method covers eight formula
cases and portable replay. A separate pinned CI job runs these
checks independently of the expensive recursive CAD suite.

```sh
python -m unittest discover -s tests -p 'test_kernel_univariate_qe.py' -v
MATHOS_MATHLIB_ROOT=/trusted/mathlib4 python -m unittest discover -s tests -p 'test_kernel_univariate_qe.py' -v
```

New CI is unconfirmed. The implementation has not yet demonstrated
successful generated proof replay in the pinned kernel. Lean
elaboration, tactic resources, intermediate coefficient growth,
memory and time remain practical constraints. The general Sturm
variation theorem, multivariate/alternating quantifier proofs,
free-parameter QE proof translation, reusable explicit proof-term
composition and continuum PDE formal refinement remain outstanding.
No Millennium Prize solution is claimed.
