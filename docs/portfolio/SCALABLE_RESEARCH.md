# Scalable parity research route

PR #358 integrated the previously bounded research pipeline into main.
This opt-in extension adds a separate versioned wide-XOR domain rather
than silently changing the existing finite-XOR checker, discovery
limits, or persisted record identities.

## Algebra and certificate replay

The wide-xor/v1 route accepts up to 256 normalized Boolean variables,
512 axioms and 4096 raw variable occurrences. Bitset Gaussian elimination
retains original-row support. Back substitution provides a consistency
witness or countermodel without exhaustive assignment enumeration.
The separate verifier checks the original row subset and the witness;
it never calls elimination. Only consistent entailments are admitted as
wide-XOR theorems. Countermodels and inconsistent inputs remain distinct.

WideSession reuses one axiom basis for multiple explicit goals on a
fixed universe, projecting witnesses back to each goal's normalized
variable order. research_batch supports up to 64 goals. The meter
counts row XORs, not total bit operations or execution time.

## Definitional parity-to-CNF encoding

For an equation of width k greater than zero, a chain of k-1 fresh
auxiliary XOR gates requires four clauses per gate and one unit clause
for the output. Thus 4(k-1)+1 clauses replace the direct parity
truth-table encoding of 2^(k-1) clauses. Constants need zero or one
clause. Axioms are conjoined with the negated goal. Each assignment to
original variables has a unique extension satisfying the gate
definitions, and the output units enforce the equation values.

The bridge reconstructs this deterministic compilation and checks
the algebraic evidence. Countermodels extend to an independently
checked SAT model. For algebraically UNSAT instances, a bounded DPLL
search adds blocking clauses for conflicting decision prefixes into
a shared clause database and attempts to close the root. The existing
reference RUP checker independently replays the complete proof.
If the proof-search or reference budget exhausts, the report retains
the checked algebraic result but has no SAT certificate or SAT record.
A verified bridge report in this case is explicitly partial: it is
not a verified RUP decision.

SAT proof search has a cap of 2 million counted clause/literal visits,
2048 additions and depth 64; the reference checker has its own budget.
The database is shared across branches within a proof, not across
separate goal queries. This is not an industrial incremental CDCL
solver. No total wall-clock resource guarantee is made.

## Persistence

The registry adds a new checker version without changing existing
finite-XOR proof semantics. Typed knowledge projections recognize
the new domain. Optional admission stores independently checked wide
entailments and separately verified SAT/RUP decisions; it requests the
wide source as provenance when available. Existing immutable records
are not rewritten. Historical proof replay does not imply current
storage availability, and quarantine still applies.

```python
from remetheon.memory.scalable_research import wide_bridge, research_batch

result = wide_bridge(knowledge, problem)
batch = research_batch(knowledge, problem, goals)
```

```sh
python -m unittest discover -s tests -p 'test_scalable_research.py' -v
python -m remetheon.memory.scalable_research_benchmark --seed 1729 --output artifacts/discovery/scalable-research.json
```

Seven regression test methods, 64 seeded small oracle cases, six
encoding-size points and 30 wide-chain queries are configured.
The benchmark compares independent vs reused algebra row XOR counts,
checks independently enumerated small classifications, and reports
SAT certificate availability separately. Direct exponential clause
counts are theoretical, not allocated. Optional timings are labeled
with their distinct workloads and do not establish a speedup.

Limits: designed synthetic controls, not an independent external
research corpus. The wide route is opt-in; existing autonomous frontier,
schema and cross-domain recognition remain at their previous bounds.
No general incremental SAT integration, formal Lean proof of this
compiler, arbitrary-domain scaling, mathematical originality, measured
runtime improvement or P versus NP conclusion is claimed.
