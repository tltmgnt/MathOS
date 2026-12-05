# Open-ended typed symbolic grammar and reusable theorem rules

This milestone extends the conjecture laboratory from a caller-supplied
finite term vocabulary to a persistent, cost-fair expression generator.
It also adds a bidirectional theorem search frontier and a replay-gated
rule registry. It does not extend the trusted Lean inference rules.

## Typed expression generation

```python
from remetheon.memory.theorem_memory import TheoremMemory, INIT_PROFILE
from mathos.research.typed_grammar import Grammar
from mathos.research.grammar_research import GrammarResearch, RuleBook

m = TheoremMemory("grammar.sqlite", timeout=30)
g = Grammar(m, "arithmetic-and-logic", ["Nat", "Prop", "Bool"])
research = GrammarResearch(g)

for event in research.run(work_budget=100):
    print(event)

book = RuleBook(m, profile=INIT_PROFILE)
m.close()
```

The reviewed sorts are Nat, Bool and Prop. Each variable is assigned a
sort; constructors have fixed argument and result sorts. The grammar
generates Nat constants, addition, multiplication, Nat and Bool
equality, Nat order, logical connectives and negation. Variables and
logical/Boolean constants have cost one, a Nat literal n has cost n+1,
and a compound term has cost one plus the sum of its child costs.
Consequently each cost layer is finite for the selected variable list,
and every finite well-sorted term in this grammar appears at a finite
layer when generation continues. There is no predetermined expression
size, literal, layer or candidate ceiling. The finite constructor
catalog and variable slots are explicit policy, not automatic invention
of new mathematical types or operators.

Content-addressed nodes store only constructor and child IDs. Every
translation replays the reachable DAG bottom-up, verifies types and
costs, checks the content identity, and binds precisely the variables
used by the proposition. Only Prop expressions enter theorem search.
The current implementation revisits already generated layer entries
to resume and is single-writer. Layer explosion, large natural values,
rendering expansion, storage and backend limits remain practical
constraints.

## Interleaved theorem search

Every generated proposition becomes a durable proof obligation, with
separate search state for the universally closed proposition and its
negation. Generation and one candidate-search action interleave in
each tick; the search agenda rotates unresolved active candidates.
Explicit reusable proof templates are tried before adaptive search.
Only fresh theorem-memory replay against the exact graph can establish
proved or refuted. Here refuted means a checked proof of the negation
of the entire universally closed proposition, not merely exhaustion or
a sampled counterexample. Deferred and unresolved candidates can be
retried. Quarantined theorem records cannot be used as evidence.

An action budget counts high-level ticks; each may perform more than one
kernel call. No mid-kernel checkpoint or hard resource isolation is
provided. The initial grammar does not yet automatically call the
counterexample-guided lab to refine arbitrary generated propositions.

## Certified rule reuse

RuleBook.register accepts same-profile, explicit replayed proof terms
whose statements are equalities, implications or biconditionals after
peeling leading universal binders. No tactic-only or unproved record
is accepted. Registration does not claim the theorem is novel.
RuleBook.instantiate uses structural closed-argument matching followed
by checked theorem specialization. RuleBook.apply specializes a rule
to a closed implication and composes it with a separately proved
premise; the exact proposed conclusion must replay. RuleBook.simplify
checks an exact closed equality with a strictly smaller right-hand
reachable DAG and returns the checked equality and proposed replacement
term. It does not perform unchecked contextual rewrites, guarantee a
canonical normal form, or modify the kernel. Proof dependencies are
retained by specialization and composition.

The registry is deliberately explicit: the caller selects proved
records to register. General cross-domain abstraction, dependent type
inference, automatic creation of new constructor signatures and
contextual congruence rewriting remain future research.

## Prior counterinstance repair

PR #386's initial real Lean counterinstance test failed while the
offline tests passed. Lean 4.14.0 registers the Nat order decidability
instance on the LE.le projection, rather than on the raw Nat.le
spelling. The repair renders natural order via LE.le, admits that
reviewed constant to the core UMIR catalog, versions the changed
conjecture project identity and retains backend diagnostics on
deferral. It does not relax theorem admission or replace kernel checks
with Python observations. The revised real-kernel CI must confirm the
repair. Existing v1 lab projects retain their old database rows; v2
uses a new identity, with no automatic migration.

## Verification

```sh
python -m unittest discover -s tests -p 'test_typed_grammar.py' -v
MATHOS_TEST_LEAN=1 python -m unittest discover -s tests -p 'test_typed_grammar.py' -v
```

Tests cover resumable cost layers, mixed sorts, malformed constructor
arguments, 220 nested logical operators, metadata tampering, unavailable
backend, checked specialization and implication application, closed
refutation, shrinking equality and quarantine. CI execution must confirm
these tests. This is open-ended expression and proof search within a
reviewed grammar, not unrestricted mathematical invention, proof-search
completeness, literature novelty, or a Millennium Prize solution.
