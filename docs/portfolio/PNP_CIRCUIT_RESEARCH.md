# P versus NP: certified finite Boolean circuit research

This is the first specialized domain-engine milestone after the general
research infrastructure (#358–368). It extends the open symbolic SAT/RUP
layer to acyclic, single-output Boolean circuits with explicit topology.
The fixed basis is constants, NOT, AND, OR and XOR; binary gates have
fan-in two and arbitrary fan-out. No application-level input-count,
gate-count, depth or certificate-size cap is introduced.

## Exact comparison and optimization research

```python
from mathos.research.pnp_circuit_engine import (
    fold_family, metrics, compare, verify_comparison,
    algebraic_certificate, verify_algebraic,
    compare_algebraic, verify_algebraic_comparison,
)

a = fold_family(257, "and", balanced=True)
b = fold_family(257, "and", balanced=False)
result = compare_algebraic(a, b)
assert verify_algebraic_comparison(a, b, result)
assert result["status"] == "equivalent"
assert metrics(a)["depth"] == 9
assert metrics(b)["depth"] == 256

certificate = algebraic_certificate(a)
assert verify_algebraic(a, certificate)
print(certificate["bounds"])
# degree=257, essential_inputs=257, depth_lower_bound=9,
# binary_gate_lower_bound=256
```

The SAT route builds a shared-input Tseitin miter asserting that the
outputs disagree. Satisfiable evidence includes a checked assignment and
an independently evaluated disagreement; unsatisfiable evidence is replayed
through the existing RUP checker. Common identical gates may share wires.
Only exact structural sharing (including argument order for commutative
gates) is used, not guessed semantic equivalence. The algebraic route
replays sparse multilinear Boolean polynomials over GF(2), comparing
their canonical forms without enumerating truth tables. This is especially
useful for structured conjunction and parity families.

## Restricted-basis lower bounds

The unique algebraic normal form (ANF) of a Boolean function has square-free
monomials, represented by bit masks serialized as hexadecimal strings.
XOR is symmetric difference of monomial sets, NOT adds the constant one,
AND is multiplication modulo x_i^2=x_i, and OR is a+b+ab.

At each input the degree is one, at constants it is zero, and NOT/XOR
do not increase the maximum degree of their inputs. At each binary AND
or OR, degree is at most the sum of the two input degrees. Therefore,
by induction in topological order, degree at an output of depth h is
at most 2^h. For degree d>0 the depth lower bound is ceil(log2(d)).
The convention for constant degree zero is lower bound zero.

An input is essential exactly when it occurs in the unique multilinear
ANF. For k essential inputs, at least k-1 binary gates are necessary in
the output cone (count edges: a connected cone with V vertices needs at
least V-1 edges, whereas unary and binary gates supply at most one and
two incoming edges respectively). The reported lower bound is max(0,k-1).
These bounds apply to every equivalent circuit in the declared basis,
not merely the supplied circuit. They are not superpolynomial lower bounds.

The checker replays the gate-by-gate ANF trace and recomputes the bounds.
It shares local polynomial arithmetic with the producer. Lean gate
lemmas check Boolean clause semantics, composition of specified input
relations, and the abstract disagreement/equivalence theorem.
The Python implementation and ANF lower-bound arguments are not yet
fully refined or formalized in Lean.

## Verification

```sh
python -m unittest discover -s tests -p 'test_pnp_circuit_engine.py' -v
lean formal/CircuitResearch.lean
```

The new CI runs gate truth-table controls, 80 seeded small circuit-pair
comparisons against exhaustive evaluation, invalid-certificate rejection,
and structured families with 128, 257 and 300 inputs. The small exhaustive
oracle is a test only; the production comparison methods do not enumerate
the full model set. Execution must be confirmed in CI.

## Research scope

This engine supports concrete finite circuit comparison, topology metrics
and elementary restricted-basis lower bounds. It does not establish a
polynomial-time SAT algorithm or a uniform asymptotic complexity separation.
Sparse ANF can have exponentially many terms; SAT and RUP search/replay can
also grow exponentially. No generic resource guarantee or P versus NP
solution is claimed. The next work includes symbolic asymptotic families,
formalization of degree/size bounds, reduction proof contracts, proof
complexity and independently held-out benchmarks.

The other Millennium research domains still require their own definitions,
engines, verified proof contracts and evaluation: analytic number theory
(Riemann), nonlinear PDE/functional analysis (Navier–Stokes), arithmetic
geometry (Birch and Swinnerton-Dyer), algebraic geometry/cohomology (Hodge),
mathematical quantum field theory (Yang–Mills mass gap), and geometric
topology (the solved Poincare conjecture as validation). This milestone
does not implement those engines.
