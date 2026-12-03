# Kernel-checked algebraic certificate translation

This milestone connects the rational preordering engine in
NS_SEMIALGEBRAIC.md to the existing pinned Mathlib theorem memory.
It also translates individual Sturm recurrence identities and
rational endpoint signs into independently checkable Lean goals.
It does not promote arbitrary CAD results to kernel theorems.

## Exact quantified goal

Given a successful rational preordering certificate for target f on
the closed basic semialgebraic set g_i >= 0, h_j = 0, reconstruct
the sparse rational polynomials and replay the original certificate.
Build a closed UMIR expression DAG for the exact real proposition

    forall x_1 ... x_n : Real,
      0 <= g_1(x) -> ... -> h_1(x) = 0 -> ... -> 0 <= f(x).

Coordinates are universally quantified, rational coefficients use
explicit natural casts, real division and negation, and exponents
are natural numbers. There are no implicit free variables. The
certificate for target minus one proves the implication to
0 <= -1, which is a contradiction on the specified feasible set.

The translation reconstructs weighted squares from each exact LDL
Gram decomposition. For each nonzero diagonal weight, the generated
Lean proof checks the weight's nonnegativity by norm_num, the square
by sq_nonneg, and each constraint product by mul_nonneg with the
appropriate hypothesis. add_nonneg combines the terms. The generated
ring identity equates the original target with the complete sum of
weighted squares and equality-ideal terms. The equality hypotheses
eliminate the ideal terms. Equality transport proves the original
target nonnegative.

Thus the kernel checks the actual polynomial identity and positivity
reasoning for the supplied rational certificate. The Python LDL
computation is not itself trusted to prove the target: an erroneous
decomposition must still pass the generated ring identity and all
sign proofs. The translator is restricted to data-only polynomial
and certificate fields; it does not accept arbitrary Lean source.
The exact graph must equal the graph reconstructed from the
certificate before any kernel execution.

## Theorem memory admission

The reviewed Mathlib constant catalog adds Nat.cast, HDiv.hDiv and
HPow.hPow. The preordering recipe is an opt-in recipe requiring the
pinned Mathlib profile. Existing theorem IDs and recipes retain their
format. The existing backend verifies the trusted checkout revision,
toolchain, exact generated source and transitive axiom audit. Only a
kernel_checked result for the exact goal is admitted.

```python
from mathos.research import semialgebraic_certificates as s
from remetheon.memory import kernel_algebraic as k
from remetheon.memory.theorem_memory import TheoremMemory

x = [{"powers":[1],"coefficient":"1"}]
one_minus_x = [{"powers":[0],"coefficient":"1"},
               {"powers":[1],"coefficient":"-1"}]
f = [{"powers":[1],"coefficient":"1"},
     {"powers":[2],"coefficient":"-1"}]
blocks = [{"constraints":[0,1],"monomials":[[0]],"gram":[[1]]}]
c = s.certificate(1,[x,one_minus_x],[],f,blocks,[])
memory = TheoremMemory("theorems.sqlite",mathlib_root="/trusted/mathlib4")
rid = k.admit(memory,c)
assert memory.replay(rid)["evidence"]["status"] == "kernel_checked"
memory.close()
```

Portable theorem export/import replays the same reviewed recipe in
the receiving kernel. A deferred, unavailable or rejected check
does not admit a theorem. The recipe is generated tactic evidence,
not an exportable explicit UMIR proof term for composition; it
therefore retains the existing limitation on term-only composition.

## Sturm proof obligations

For a nonzero rational univariate polynomial, construct its
squarefree part and normalized Sturm chain using the existing
engine. For each nonterminal triple A,B,C, reconstruct the exact
quotient q and positive rational normalization c such that

    A = q B - c C.

The translator returns a universally quantified real polynomial
equality for each triple; admit_sturm submits these using the
existing reviewed ring strategy. For rational endpoint samples,
sturm_endpoint_goals generates one closed equality or strict
inequality per chain term with its exact sign, and
admit_sturm_endpoints submits them through norm_num. The resulting
individual theorems are stored only if the kernel proves them.

These are useful ingredients of a proof-producing Sturm checker.
They do not yet certify squarefree factorization, derivative
correctness, normalization positivity as a separate formal
statement, root counts, completeness of an isolating cover, or
sign-invariance and quantified CAD correctness. No CAD truth
value is automatically admitted as a kernel theorem. The separate
CADResearchMemory assurance boundary remains unchanged.

## Verification

```sh
python -m unittest discover -s tests -p 'test_kernel_algebraic.py' -v
MATHOS_MATHLIB_ROOT=/trusted/mathlib4 python -m unittest discover -s tests -p 'test_kernel_algebraic.py' -v
```

Four ordinary regression tests cover exact graph binding, tamper
rejection, non-diagonal rational Gram decompositions, ideal terms,
Sturm obligations and rejection of deferred admissions. Two additional
tests require actual pinned Mathlib: generated preordering proofs,
zero-dimensional inputs, portable kernel replay and individual
Sturm recurrence/endpoint proofs. CI runs the suite before and
after installing the pinned backend. New CI confirmation is required;
no local execution is claimed.

No fixed application-level degree, dimension, monomial count or
Sturm-chain length ceiling is imposed. Python representation,
generated expression growth, Lean elaboration, tactic heartbeats,
memory and time remain practical constraints. This is a reviewed
proof-producing fragment, not a complete decision procedure for
arbitrary mathematics. Full Sturm and recursive CAD proof translation,
general explicit proof-term extraction and continuum PDE formal
refinement remain outstanding. No Millennium Prize solution is claimed.
