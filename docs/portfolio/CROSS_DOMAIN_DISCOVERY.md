# Cross-domain mathematical discovery

The opt-in hybrid engine extends the typed IR (#356) with the reverse
direction: bounded Boolean CNF to an affine GF(2) system when exact.
It enumerates models, translates by an anchor, checks closure under XOR
of differences, and recovers a basis of the orthogonal complement.
A concrete missing closure point certifies nonaffineness. Empty and full
solution sets are represented separately. Explicit variable count preserves
free coordinates omitted by the algebraic equations.

The correspondence verifier compares all assignments of the original
CNF and reconstructed equations. This is an exhaustive finite check,
not a Lean formalization of the general transformation theorem.

## Hybrid planning

Given a CNF and a parity goal, the engine forms the original CNF
conjoined with the negated goal. Affine inputs use the existing schema
optimizer with metacognitive fallback, plus independent SAT/RUP replay.
Nonaffine inputs remain in the SAT domain: no affine approximation is
used as a proof. Full assignment enumeration supplies countermodels;
a bounded postorder blocking-clause tree supplies UNSAT evidence,
using only variables actually present in the query. Source inconsistency
is distinguished from entailment. For compatibility the PROVED status
string is inherited from finite XOR even for a SAT-only proof of a
parity goal; algebra=null explicitly denotes no algebra certificate.

Both source and target evidence and their correspondence are checked
before any admission. Optional persistence admits the CNF decision
and, for affine verified entailments only, the XOR proof with the
SAT record and available route source IDs as requested provenance.
Existing immutable records are never rewritten; requested provenance
may therefore differ from stored provenance. Historical evidence
replay does not establish current storage availability.

Discovery enumerates sparse parity goals (width one to three, both
RHS values), shares an in-session schema optimizer and rejects
inconsistent seeds. This is deterministic bounded enumeration, not
general autonomous conjecture synthesis.

```python
from remetheon.memory.cross_domain_discovery import (
    recognize_affine, hybrid_prove, verify_hybrid, discover_hybrid,
)

cnf = [[1, -2], [-1, 2]]
report = recognize_affine(2, cnf)
goal = {"variables": ["x1", "x2"], "rhs": 0}
proof = hybrid_prove(knowledge, 2, cnf, goal)
assert verify_hybrid(knowledge.registry, proof)
discovery = discover_hybrid(knowledge, 2, cnf)
```

```sh
python -m unittest discover -s tests -p 'test_cross_domain_discovery.py' -v
python -m remetheon.memory.cross_domain_benchmark --output artifacts/discovery/cross-domain.json
```

Seven regression methods and eight designed benchmark cases plus
14 conjecture evaluations are configured. The benchmark uses independent
assignment enumeration and replay. Maximum input: six Boolean variables,
128 clauses, 768 literal occurrences; discovery evaluates at most 24
goals. Search and refutation generation are exponential in the variable
count and restricted to these bounds. No arbitrary Lean translation,
cross-domain theorem synthesis beyond this fragment, formal Lean proof
of the transformation, independently held-out research result, speedup,
mathematical novelty or P versus NP claim.
