# Counterexample-guided mathematical conjecture discovery

This milestone implements a durable conjecture laboratory on top of the
existing theorem memory and adaptive proof search. The initial discovery
language is exact natural-number arithmetic, not arbitrary mathematical
theory invention. Every new candidate starts unproved.

## Generate and refine arithmetic laws

```python
from remetheon.memory.theorem_memory import TheoremMemory, MATHLIB_PROFILE
from mathos.research import nat_conjectures as nat
from mathos.research.conjecture_lab import ConjectureLab

u = nat.universe(2, [
    {"op":"var","index":0},       # x
    {"op":"var","index":1},       # y
    {"op":"nat","value":0},
    {"op":"nat","value":1},
    {"op":"mul","left":0,"right":1},
])
memory = TheoremMemory("conjectures.sqlite")
lab = ConjectureLab(memory,"natural-arithmetic",u)
for sample in [[0,2],[1,2],[2,2]]:
    lab.add_sample(sample)

candidate = lab.propose(nat.law(u,["le",4,1]))  # forall x y, x*y <= y
event = lab.step()
# With a working pinned Lean backend, the exact instance x=y=2
# is checked as a counterinstance, since 4 is not <= 2.
assert event["status"] == "counterinstance_checked"
children = list(lab.expand(candidate))
# Among the new hypotheses is x <= 1 -> x*y <= y.
# This child is still a conjecture until its own universal proof replays.
for event in lab.run(work_budget=20,expand=True):
    print(event)
memory.close()
```

Use the same database, project name, term universe and profile to resume.
The caller can instead select MATHLIB_PROFILE with a pinned Mathlib
checkout passed to TheoremMemory for access to reviewed Mathlib tactics.
The finite term universe is a topologically ordered DAG supporting
natural constants, variables, addition and multiplication. Equality
and order comparisons are generated across distinct term indices.
Conjunctive hypotheses are represented as nested implications.
There is no application-level variable, DAG-node, integer, sample,
candidate or premise-count cap. The supplied term vocabulary is
finite and fixed per project; automatic unbounded term synthesis is
not implemented.

The generate() iterator proposes every comparison with at least one
observed positive example. sample_more(count) extends the exact sample
set using maximum-coordinate shells over Nat^n. Every tuple eventually
appears if enumeration continues; the implementation skips persisted
samples on restart rather than storing a separate shell cursor.
A caller may add targeted assignments. Finite sample success is not
a theorem, and false observations are intentionally retained.

## Counterinstance and guard semantics

For a candidate forall x, H(x) -> C(x), a failing assignment a must
satisfy every premise and fail the conclusion in exact Python natural
arithmetic. The identical translator creates the closed proposition
not (H(a) -> C(a)), which is independently checked using the pinned
Lean decide tactic and stored as an exact theorem recipe. If kernel
replay is unavailable or fails, the candidate is deferred and cannot
expand through this counterinstance route. The checked closed
instance and its explicit assignment witness refute the universal
law mathematically; the API does not additionally construct a
kernel proof of the negation of the whole universal statement.

Given a fresh checked counterinstance, the refinement iterator
proposes one additional equality/order premise at a time, retaining
existing premises. The new premise must exclude all currently known
applicable failures and retain at least one applicable positive
example. The conclusion itself is disallowed as a premise. These
are finite-data heuristic restrictions, not proof of nonvacuity,
minimality or necessity. Later samples can refute a refinement.
A child must acquire its own universal proof; parent evidence is
research provenance rather than a logical proof dependency.

## Generalization and local novelty screening

generalize_verified(memory,left,right,domain,profile=...) replays
both source theorems and invokes the existing scoped anti-unification
engine on the same formal profile. The returned candidate has source
record IDs and a local screen, but remains an unproved obligation.
It can be submitted to the existing theorem queue. implication(a,b)
constructs a formal obligation A -> B for a strength comparison.
Neither constructing an implication nor matching a schema establishes
entailment. No unformalized cross-domain calculation is imported as
a proof premise.

The screen() function searches replayable local theorem memory for
alpha-equivalent statements and syntactic schema matches. Its results
are known_alpha, schema_match_hint or no_local_match. The pre-search
screen is persisted with each searched candidate. Schema matches are
not certified implications. No local match is not evidence of novelty
in the mathematical literature or even absence of a definitional
equivalence in Mathlib. External expert novelty review remains necessary.

## Evidence, scheduling and verification

The lab stores content-addressed laws, assignments, proof references,
counterinstances and refinement edges in SQLite. Status reads freshly
replay the relevant theorem and bind it to the exact universal or
closed-instance graph. Quarantining a proof invalidates that usable
status. Candidate discovery and adaptive theorem search are separate
from theorem admission. Unresolved and deferred candidates can be
explicitly retried after additional samples or strategy changes.
The single-writer scheduler rotates continuing candidates, and the
optional work budget counts high-level candidate actions, not every
kernel call or child proposal. No mid-kernel checkpoints are provided.

```sh
python -m unittest discover -s tests -p 'test_conjecture_lab.py' -v
MATHOS_TEST_LEAN=1 python -m unittest discover -s tests -p 'test_conjecture_lab.py' -v
```

Tests cover exact sampling, guard discrimination, invalid input,
restart/deduplication, a 250-node universe, 1000 generated relations,
missing backend deferral and actual Lean proof/counterinstance replay,
quarantine and generalization from checked examples. CI must confirm
execution. These are authored regression cases, not original
mathematical discoveries or held-out benchmarks.

Current limitations include finite caller-selected term vocabularies,
expensive relation enumeration and exact arithmetic, incomplete
proof strategies, finite resources, local-only novelty screening,
no automatic general cross-domain conjecture invention, and no
new Millennium theorem. The next research direction is systematic
grammar expansion, typed inference-rule synthesis and externally
reviewed mathematical discovery experiments.
