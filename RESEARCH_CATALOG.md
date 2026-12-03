# REMETHEON AI — Research catalog

**Mathematical Memory Intelligence** · *Every insight remembered. Every proof advanced.*

REMETHEON AI is the mathematical research and learning platform, including the **TECT-X** proof-assurance toolkit. Repository-wide legacy identifier migration is staged for review; existing Python imports, evidence identifiers and historical research records remain compatible until that migration is validated.

The current implementation includes TECT-X proof-gap analysis, evidence audits and **scoped** Lean verification. Temporal mathematical memory (`Remetheon Chronicle`), a unified researcher experience (`Remetheon Research`) and a student learning assistant (`Remetheon Scholar`) are **planned product experiences**, not shipped hosted product services or AI tutoring services. Repository-local mathematical memory and the opt-in v2 research agenda are separate implemented backend components. The brand does not imply proof of open conjectures or formalization fidelity for arbitrary informal mathematical arguments.

[REMETHEON brand and product guide](docs/brand/REMETHEON.md) · [Versioned brand identity](docs/brand/remetheon.brand.json)

---

## Continuous adaptive research

A separate operator-run persistent prove/refute coordinator supports checkpoint recovery, fair local and opt-in live proposal scheduling, authenticated worker exchange, and replayed structural generalization. There is no fixed total search-action ceiling; bounded CI remains reproducible. See [continuous research](docs/portfolio/CONTINUOUS_RESEARCH.md) for setup, cost controls and assurance boundaries.

## Competitive excellence and Topological Gap Analysis

The [competitive gap analysis](docs/portfolio/COMPETITIVE_GAPS.md) models ten evidence-gated engineering acceptance requirements, computes exact completion and blocking sets, prioritizes prerequisite work and replays evidence-bound reports. It is not a numerical competitive rating or mathematical theorem certification.

## Competitive research integration (opt-in)

The [competitive research guide](docs/portfolio/COMPETITIVE_RESEARCH.md) describes the structured learned-prover adapter, frozen benchmark inventory audit, automatic stored-rule retrieval, signed worker exchange, and loopback-only local research dashboard. These are scoped implementation additions; no external learned-model benchmark performance, full formal refinement, hosted integration, or peer acceptance is claimed.

<!-- research-workbench:start -->
## Research workbench

[Open this repository's private workbench](https://mathos-research-workbench.troturn31.chatgpt.site) · [All repository workbenches](https://tltmgnt-research-workbenches.troturn31.chatgpt.site)

The hosted interface requires ChatGPT sign-in and access to the private Site. It supports browser-local research records, evidence fingerprints and workspace export. It is a prototype: no live AI model or repository backend is connected, and it does not establish external validation.
<!-- research-workbench:end -->


**Research software and a proposed framework for checking, explaining, and experimentally evaluating AI-generated claims.**

MathOS connects mathematical reasoning, Topological Gap Analysis Ω, DTI Ω, and HedgeOps Ω into a disciplined workflow for analyzing systems, diagnosing structural gaps, designing interventions, and learning from observed outcomes.

> **Core principle:** A result becomes useful knowledge when we can check it, explain why it works, identify where it applies, and recognize where it fails.

## Open-ended certified mathematical research (v2)

The [open research engine](docs/portfolio/OPEN_RESEARCH.md) extends the [certified integration pipeline](docs/portfolio/CERTIFIED_INTEGRATION.md) with an opt-in symbolic research path. Its design removes predetermined numerical ceilings on finite Boolean/GF(2) input size, transformation length, parity width, candidate count and portable bundle size, rather than merely increasing the old limits.

| Capability | Open research v2 |
|---|---|
| Symbolic SAT | Iterative DPLL, unit propagation, replayable SAT assignments and RUP refutations |
| Linear algebra | GF(2) Gaussian elimination with model or original-row contradiction certificates |
| Cross-representation discovery | SAT-guided affine hull construction, certified in both directions |
| Parity reasoning | Arbitrary finite width using linear-size auxiliary XOR-gate encodings |
| Transformation planning | Caller-proposed, arbitrary finite CNF equivalence chains with independently replayable evidence |
| Mathematical research memory | SQLite agenda with verified per-objective records and restartable conjecture enumeration |
| Formal foundations | Lean statements for arbitrary-length equivalence, entailment preservation and recursive parity semantics |

The v2 path has no fixed six-variable, 128-clause, 768-literal, three-edge, 24-candidate or two-million-byte application-level ceiling. Mandatory full-model enumeration is replaced by symbolic methods; general SAT may still require exponential search and proof size. The existing bounded v1 APIs and immutable proof identities remain available for compatibility.

### Quick start: symbolic research and persistent discovery

```python
from remetheon.memory.open_research import export_bundle, verify_bundle, normalize
from remetheon.memory.open_affine import recognize, verify_recognition
from remetheon.memory.open_agenda import ResearchAgenda

n = 16
seed = [[1], [2], [1, -1]]

bundle = export_bundle(n, seed, [normalize(n, seed)], [1, 2], 0)
assert verify_bundle(bundle)

report = recognize(n, seed)
assert verify_recognition(n, seed, report)

agenda = ResearchAgenda("agenda.sqlite", n, seed)
try:
    print(agenda.step())  # Commit one checked objective; resume on restart.
finally:
    agenda.close()
```

```sh
python -m unittest discover -s tests -p 'test_open_research.py' -v
lean formal/OpenResearch.lean
```

**Verification status:** In the [first PR #360 CI run](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46176501821), the new Python regression suite and preceding memory checks passed. The new Lean check initially failed at the recursive gate-chain proof. The correction subsequently passed the [PR #360 memory workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46177013726). Tests cover 160-variable parity, 256-variable linear systems, 40-edge chains and 46 candidate evaluations across a restart. These are designed regression cases, not an independently replicated performance benchmark.

**Long-term objective:** build an extensible research system that can pursue all Millennium Prize problem domains through reusable verified mathematical knowledge, symbolic abstraction, general proof decomposition and specialized mathematical engines. The v2 implementation is currently finite Boolean/GF(2) only; general Mathlib integration, heterogeneous proof graphs, distributed search, infinite-dimensional reasoning and independent mathematical discovery remain research goals. Removing fixed software ceilings does not guarantee termination, efficient SAT solving or solutions to open problems.

[Implementation and usage guide](docs/portfolio/OPEN_RESEARCH.md) · [Python source](remetheon/memory/open_research.py) · [Lean source](formal/OpenResearch.lean) · [Regression suite](tests/test_open_research.py)

## General theorem reasoning and Mathlib integration

The [general theorem foundation](docs/portfolio/GENERAL_THEOREM.md) introduces
a data-only mathematical expression graph for types, functions, dependent
binders, quantified propositions and explicit proof terms. The pinned Lean
core checks exact goals, with a transitive axiom audit.

The [Mathlib theorem-library profile](docs/portfolio/MATHLIB_THEOREM_LIBRARY.md)
extends that contract to Lean 4.14.0 and Mathlib revision
`4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84`. It supports direct application of
reviewed library lemmas, plus symbolic strategies such as ring normalization,
linear arithmetic and library search. The initial replay tests target
real, complex and rational-number identities. The reviewed constant
vocabulary can grow; this is not yet a general mathematical domain engine.

See the setup guide and [dedicated verification workflow](.github/workflows/mathlib-theorems.yml).
The [PR #362 Mathlib workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46177738431) completed successfully. No open-problem theorem, independent
mathematical novelty, or universal proof-search capability is claimed.

## Persistent mathematical theorem intelligence

The [indexed theorem-memory layer](docs/portfolio/THEOREM_MEMORY.md)
stores content-addressed general theorem graphs and replayable proof recipes
in SQLite, with exact-goal and structural-symbol indexes. It supports pinned
Lean/Mathlib replay, transitive dependency verification, checked application of
explicit stored proof terms and quarantine propagation. Every usable theorem
read requires fresh proof replay; retrieval similarity alone is not proof.
No fixed application-level library-size or dependency-depth cap is imposed.

The layer is opt-in and single-writer; the [PR #363 Mathlib and theorem-memory workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46178308441) passed.
Tactic-only recipes support exact reuse but not exported proof-term
composition yet. General unification, recursive proof planning and
distributed mathematical knowledge storage remain future work.

## Recursive mathematical proof discovery

The [recursive proof-discovery agenda](docs/portfolio/PROOF_DISCOVERY.md)
automatically decomposes supported closed logical goals into intermediate
lemmas, explores alternative disjunction routes and retrieves stored
implications to construct additional obligations. Every admitted intermediate
proof and final conclusion is independently replayed in Lean through the
persistent theorem-memory layer. SQLite checkpoints preserve pending goals
and routes across restarts without fixed application-level depth or goal-count
ceilings. Unresolved and deferred outcomes are not mathematical refutations.

This initial planner supports closed logical constructors and exact rendered
consequent matching; quantified schema instantiation, contextual hypotheses,
induction, generalized abstraction and distributed research remain future
work. The [PR #364 verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46179001938) passed.

## Mathematical abstraction and quantified theorem schemas

The [theorem-schema engine](docs/portfolio/THEOREM_SCHEMA.md) proposes
universal conjectures by structural anti-unification of two binder-free
examples, matches quantified theorem patterns with binder-aware syntax,
and specializes stored explicit proofs through checked applications.
The recursive discovery agenda now tries schema reuse automatically.
An abstraction is only a conjecture until a fresh Lean proof succeeds;
similarity or agreement on examples is not evidence of universality.

This initial abstraction layer uses a caller-supplied parameter domain and
closed inferred arguments. Higher-order unification, automatic domain
inference, hierarchical theory discovery and cross-profile reasoning remain
future work. The [PR #365 verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46179510165) passed.

## Adaptive proof-strategy research and metacognition

The [adaptive research engine](docs/portfolio/ADAPTIVE_RESEARCH.md)
coordinates reviewed Lean/Mathlib tactics and recursive proof discovery
through persistent, context-specific strategy observations. Smoothed
success estimates and exploration bonuses prioritize methods while
preserving a turn for alternatives. Each accepted theorem is replayed
through the pinned kernel; failures and deferrals are not refutations.
A durable research round can resume after restart or a caller-selected
work budget, and retry with updated mathematical knowledge.

The initial learning policy ranks a reviewed finite catalog rather than
inventing new tactics or inference rules. It is single-writer and serial;
held-out performance comparisons, difficulty calibration, distributed
research and automatic proof-pattern synthesis remain outstanding.
The [PR #366 adaptive research CI workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46179935674) passed.

## Hierarchical mathematical theory discovery

The [theory-discovery frontier](docs/portfolio/THEORY_DISCOVERY.md)
proposes higher-level quantified abstractions from verified theorem families,
including shared binder structure and type-level parameters. Reviewed proof
patterns generate candidate explicit proofs; Lean must establish the new
theorem independently. Checked partial specializations witness abstraction
edges back to the source theorems. Newly verified schemas can become inputs
to subsequent abstraction rounds, with durable frontier state and optional
work budgets.

This is scoped structural theory discovery, not unrestricted invariant
invention or higher-order unification. Candidate parameter domains are
caller-supplied and the initial proof patterns cover equality reflexivity
and identity implications. The [PR #367 verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46180610400) passed.

## Parallel continuous mathematical research

The [parallel research coordinator](docs/portfolio/PARALLEL_RESEARCH.md)
supports durable leased work queues, isolated local worker processes,
competing proof methods and a central theorem admission gate. Expired leases
can be reclaimed and stale results cannot be published. Workers exchange
dependency-first portable theorem records; the trusted central verifier
replays them against the exact submitted goal before shared admission.
Continuous CLI polling and persistent worker scratch databases support
ongoing research with caller-defined resource budgets.

This is a local multi-process coordinator with data-only interfaces for
external transports, not a deployed multi-host cluster. Automatic lease
renewal, authenticated transport, live knowledge replication and distributed
consensus are not implemented. The [PR #368 verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46181116603) passed.

## Specialized P versus NP circuit research

The [Boolean circuit research engine](docs/portfolio/PNP_CIRCUIT_RESEARCH.md)
provides explicit fan-in-two circuits, arbitrary finite AND/OR/XOR families,
SAT/RUP disagreement certificates and exact algebraic normal form
comparison with replayable local traces. It derives restricted-basis
depth and binary-gate lower bounds from polynomial degree and essential
input support. The tests include 128-, 257- and 300-input families; Lean
lemmas establish gate semantics and abstract miter equivalence.

This is the first specialized domain-engine milestone. It does not establish
asymptotic superpolynomial bounds, polynomial-time SAT or a P versus NP
solution. Full Lean refinement and other Millennium domain engines remain
outstanding. The [PR #369 verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46181679361) passed.

## Specialized Riemann hypothesis analytic number theory research

The [analytic number theory engine](docs/portfolio/ANALYTIC_NUMBER_THEORY.md)
provides outward-rounded exact rational interval arithmetic, complex zeta
and eta point enclosures with explicit analytic tail bounds, replayable
certificates, lazy precision refinement and exact finite prime-counting
certificates. The formal Mathlib contracts bind the actual RiemannHypothesis
proposition and replay known zeta identities, symmetry and nonvanishing in
the right half-plane.

There is no fixed application-level precision or term-count ceiling.
Point enclosures are not zero counts or whole-region proofs. The analytic
remainder arguments and Python implementation are not fully refined in
Lean, and the Riemann hypothesis remains unresolved. The [PR #370 verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46182359784) passed.

## Specialized Navier–Stokes Fourier research

The [exact Fourier–Galerkin engine](docs/portfolio/NAVIER_STOKES_RESEARCH.md)
computes three-dimensional incompressible periodic vector-field transport,
Leray projection, pressure, viscosity, energy and Sobolev norms using
Gaussian rational coefficients. It checks exact instantaneous energy
dissipation and reports the full projected derivative outside the retained
spectral modes, distinguishing truncated equilibria from genuine stationary
solutions of the stated periodic equations. Lean/Mathlib contracts cover
modal projection, local triad cancellation and conditional energy bounds.

There is no fixed application-level frequency, mode-count or integer
Sobolev-order ceiling. This unforced periodic spectral model does not
establish global regularity, verified time evolution, or the full Clay
problem. The [PR #371 verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46182838817) passed.

## Specialized Birch and Swinnerton-Dyer arithmetic geometry research

The [BSD arithmetic geometry engine](docs/portfolio/BSD_RESEARCH.md)
provides exact rational arithmetic on nonsingular integral short
Weierstrass curves, discriminant and j-invariants, good-prime point
counts with independently checked fiber counts, Frobenius traces,
local Euler factors, multiplicative Dirichlet coefficients and
nontorsion witnesses using good-reduction torsion bounds. The pinned
Lean/Mathlib contracts connect model invariants and rational-point
group laws to the library's elliptic curve definitions.

No fixed application-level prime, scalar or local exponent ceiling
is imposed. The engine does not determine general Mordell-Weil rank,
analytic rank, the complete L-function or the BSD conjecture.
The arithmetic certificates are not fully refined in Lean.
The [PR #373 verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46183437925) passed.

## Specialized Hodge conjecture algebraic and cohomological research

The [Hodge research engine](docs/portfolio/HODGE_RESEARCH.md)
provides sparse exact rational polynomial ideals, Gröbner basis certificates
with original-generator provenance, ideal membership and nonmembership
witnesses, finite rational cochain complexes with checked ranks and
harmonic representatives, and explicit cycle-class calculations for
products of complex projective spaces using their known cohomology ring.
Pinned Lean/Mathlib contracts cover differential exactness, zero-energy
and ideal closure principles.

No fixed application-level variable count, degree or complex dimension
ceiling is imposed. The projective-family model is a known special case,
not an algorithm for arbitrary smooth projective varieties. General Hodge
structures, geometric cycle-class maps and end-to-end Lean refinement
remain outstanding. The [PR #375 verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46184091478) passed.

## Specialized Yang–Mills gauge and finite spectral research

The [Yang–Mills research engine](docs/portfolio/YANG_MILLS_RESEARCH.md)
supports exact Gaussian rational SU(n) matrices, traceless anti-Hermitian
Lie algebra elements, nonabelian periodic lattice links, Wilson plaquette
actions and checked gauge covariance. A finite covariant Laplacian and
rational spectral-gap checker use rank witnesses and nonnegative
diagonal factorizations. Pinned Lean/Mathlib contracts cover plaquette
covariance, trace invariance and spectral positivity.

No fixed application-level lattice size or matrix dimension ceiling is
introduced. These are finite classical lattice and operator certificates,
not quantum Yang–Mills existence, continuum reconstruction or a uniform
physical mass gap. Full Lean refinement remains outstanding. New CI is
pending.

The [PR #376 verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46184597118) passed.

## Specialized Poincaré geometric topology validation

The [Poincaré validation engine](docs/portfolio/POINCARE_VALIDATION.md)
checks closed connected finite simplicial 3-manifolds through spherical
vertex links, constructs fundamental-group presentations, replays Tietze
generator elimination and validates all four three-dimensional bistellar
moves. It can recognize specific 3-spheres using the already-established
Poincaré theorem, and can reuse rational cohomology certificates from
the Hodge research engine. Pinned Lean/Mathlib contracts cover local
group and boundary algebra.

No fixed application-level tetrahedron, generator or move-count ceiling
is imposed. The seven initial domain-engine milestones now have
implementations; this is infrastructure coverage, not a claim that
MathOS has solved the six open Millennium Prize problems. Ricci flow,
complete sphere recognition, end-to-end Lean refinement and independent
advanced research evaluation remain outstanding. New CI is pending.

## Unified Millennium research frontier

The [unified research coordinator](docs/portfolio/UNIFIED_MILLENNIUM_RESEARCH.md)
integrates nineteen exact operation contracts across all seven initial
domain engines and the existing Lean/Mathlib theorem queue. It provides
typed automatic routing, durable leased tasks, separately replayed domain
evidence and formal proof admission, persistent provenance, reviewed
cross-domain follow-ups, continuous local worker polling and an external
JSONL evaluation runner.

Domain evidence is explicitly not kernel-checked theorem evidence.
The integration supports finite and scoped research, not arbitrary
conjecture invention, independent held-out theorem-solving performance
or solutions of the open Millennium problems. Full mathematical
refinement and independently supplied advanced evaluations remain
outstanding. The [merged integration verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46185700380) passed.

## Mathematical intelligence evaluation and proof reconstruction

The [theorem reconstruction benchmark](docs/portfolio/THEOREM_BENCHMARK.md)
supports precommitted external UMIR corpora with explicit provenance,
train/test split validation, blind proof and refutation search, fixed-tactic
and cold/warm adaptive comparisons, and fresh-kernel replay of portable
proof evidence. The included 15-case public-source starter corpus uses
pinned Mathlib declarations and authored negative controls. A manual
workflow exports the corpus, engine revision, digest, summary and replay
package.

This starter corpus is not independently held out or an advanced
mathematical performance result. Semantic review, independently curated
advanced problems, resource-isolated repeated trials and expert novelty
assessment remain outstanding. The [PR #381 verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46186787105) passed; the full public experiment is not confirmed.

## Counterexample-guided mathematical conjecture discovery

The [conjecture laboratory](docs/portfolio/CONJECTURE_DISCOVERY.md)
generates exact natural-arithmetic law candidates, expands sample sets,
checks concrete counterinstances in pinned Lean, proposes discriminating
premises, and sends universal conjectures through durable adaptive
proof search. It supports scoped abstraction from replayed theorems,
formal strength-comparison obligations and local alpha/schema novelty
screening. Samples and candidate provenance are never theorem evidence.

The initial term vocabulary is finite and caller-selected, with no fixed
application-level candidate, sample or premise count ceiling. General
cross-domain conjecture generation, systematic term synthesis, independent
novelty review and advanced discovery experiments remain outstanding.
New CI is pending.

## Open-ended typed symbolic grammar and theorem-rule discovery

The [typed grammar research engine](docs/portfolio/TYPED_GRAMMAR.md)
generates arbitrarily large well-sorted Nat, Bool and Prop expressions
in finite cost layers, persists its expression DAG and dual proof/refutation
frontier, and supports replay-checked rule specialization, implication
application and size-decreasing equality witnesses. Unlike the earlier
fixed term universe, the reviewed constructor grammar expands without a
predetermined expression-size ceiling. Every generated proposition remains
unproved until pinned Lean replay. Rule registration requires explicit
checked theorem evidence.

New CI is pending. The fixed sort/constructor catalog, caller-selected
variable slots and explicit rule registration remain policy boundaries;
automatic dependent type discovery and contextual rewriting are not
implemented. The preceding conjecture lab's Nat order decidability
repair passed [real-kernel CI](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46188176899); the [grammar workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46188394889) passed on its feature branch.

## Dependent mathematical theory construction

The [dependent theory engine](docs/portfolio/DEPENDENT_THEORY.md)
provides immutable typed inline definitions, checked inhabitant synthesis
for caller-supplied dependent function types (including finite-index
families), and dependency-preserving contextual equality and transitivity
recipes. Definitions and equality proofs replay in pinned Lean; portable
proof exchange and quarantine use the existing theorem-memory contracts.
The prior open-ended grammar implementation is included for integration
into main.

These are checked inline structures, not new trusted Lean declarations
or automatic discovery of arbitrary dependent types. Contextual equality
currently uses closed nondependent functions and explicit proof terms.
The [PR #388 pinned verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46189208297) passed.

## Finite algebraic hierarchy and structure discovery

The [algebraic hierarchy engine](docs/portfolio/ALGEBRAIC_HIERARCHY.md)
constructs and checks explicit finite groups, rings, fields and left
modules, discovers field promotions and homomorphisms, verifies
isomorphisms and inverses, constructs binary products with concrete
universal-property witnesses, and transports typed universal equations
and counterexamples through verified isomorphisms. Scoped pinned
Lean/Mathlib contracts cover homomorphism preservation, transport and
product uniqueness.

No fixed application-level carrier size, equation depth or search
candidate ceiling is introduced. The results are replayed finite-model
evidence, not automatically kernel-admitted theorems. General infinite
algebraic hierarchies, arbitrary type-class inference, full Lean refinement
and original advanced discoveries remain outstanding. New CI is pending.

## Finite category theory and universal mathematical abstraction

The [category abstraction engine](docs/portfolio/CATEGORY_ABSTRACTION.md)
checks finite category axioms, functors, natural transformations and
quasi-inverse equivalences, and enumerates limits and colimits of
arbitrary supplied finite diagram shapes with unique mediator witnesses.
A bridge constructs full finite subcategories of the reviewed algebraic
hierarchy from actual homomorphisms and their composition. Scoped pinned
Mathlib contracts cover functoriality, naturality and universal properties.

There is no fixed application-level object, arrow, diagram-size or
candidate-count cap. Universal properties are relative to the supplied
finite ambient category. Infinite categories, higher categories, general
theorem transport and full Lean refinement remain outstanding. New CI
passed in the [PR #390 pinned verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46190420718) on its feature branch.

## Symbolic infinite-domain polynomial and sequence reasoning

The [symbolic infinite-domain engine](docs/portfolio/SYMBOLIC_INFINITE.md)
normalizes natural-number polynomial DAGs exactly over the entire
infinite domain, constructs separating natural assignments without
Cartesian model enumeration, checks polynomial telescoping conditions,
and generates universal partial-sum formulas for pinned Mathlib
induction replay. Separate formal contracts cover recurrence uniqueness,
scaled telescoping and additive maps on Nat. The verified category
abstraction from #390 is included for integration into main.

There is no fixed application-level variable, polynomial degree or
summation-index ceiling. Polynomial expansion and backend resource
costs remain; convergence, directed limits, metric completion, arbitrary
infinite structures and general induction synthesis are outstanding.
New CI is pending.

## Certified mathematical analysis and convergence

The [certified analysis engine](docs/portfolio/CERTIFIED_ANALYSIS.md)
computes exact epsilon-N and Cauchy moduli for reviewed geometric and
reciprocal sequences, absolute tails and sum enclosures for geometric
and p-series, uniform convergence witnesses for polynomial geometric
families, and polynomial continuity and differentiation moduli on real
domains. Seven scoped pinned Mathlib contracts cover known convergence,
summability, derivative and Cauchy results.

No fixed application-level precision, sequence index or polynomial
degree ceiling is introduced. The numerical certificates use exact
rational replay, not end-to-end kernel refinement. General metric spaces,
completion, arbitrary series and infinite-dimensional analysis remain
outstanding. New CI is pending.

## Certified functional analysis and infinite Hilbert structures

The [functional analysis engine](docs/portfolio/FUNCTIONAL_ANALYSIS.md)
certifies Euclidean operator norm bounds by exact PSD factorization,
affine contraction and Picard residual errors, infinite square-summable
geometric-tail vectors, exact inner products and projection errors,
eventually constant diagonal operator norms and spectra, infinite
fixed points and weighted Fourier coefficient energies. Five scoped
pinned Mathlib contracts cover general operator norms, complete metric
fixed-point existence and uniqueness, and residual bounds.

There is no fixed application-level dimension, iteration, tail index
or weight-order ceiling. Infinite vectors and operators are restricted
symbolic families, and the rational checker is not formally refined
end to end. General Banach spaces, arbitrary spectral measures and
nonlinear PDE existence remain outstanding. The [PR #393 pinned verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46193355622) passed on its feature branch.

## Certified nonlinear analysis and periodic PDE approximation

The [nonlinear PDE engine](docs/portfolio/NONLINEAR_PDE.md)
constructs full Fourier/time-polynomial residuals for the scalar
semilinear heat equation and certifies local mild solutions in an
infinite weighted Wiener space using explicit contraction and
invariant-ball bounds. It also provides exact residual moments,
Taylor approximations, and coercive periodic elliptic variational
certificates with L2, derivative and H1 error estimates. Five
scoped pinned Mathlib contracts cover the underlying algebra and
metric inequalities.

No fixed application-level frequency, time-polynomial degree or
weight-order ceiling is imposed. The analytic theorem dependencies
are not fully formalized in Lean. General nonlinear vector PDEs,
compactness, global regularity and continuum quantum field theory
remain outstanding. The [PR #394 pinned verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46193530676) passed on its feature branch.

## Exact measure integration, weak convergence and compactness

The [measure and compactness engine](docs/portfolio/MEASURE_COMPACTNESS.md)
provides exact rational step-function Lebesgue integrals, integer Lp
powers, conditional expectations and dyadic L2 approximation moduli,
distributional jump measures, finite epsilon-net certificates for
entire weighted infinite l2 balls, and explicit weak versus strong
convergence and lower semicontinuity witnesses for moving modes.
Six scoped pinned Mathlib contracts cover tail, energy, projection
and jump inequalities.

There are no fixed application-level partition, precision, grid
dimension or index ceilings. The numerical evidence is not an
end-to-end Lean proof of compactness. General measures, arbitrary
weak subsequence extraction and nonlinear Galerkin-to-continuum
convergence remain outstanding. The [PR #395 pinned verification workflow](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/46194228415) passed.

## Quantitative Galerkin-to-continuum Navier–Stokes reasoning

The [Galerkin continuum engine](docs/portfolio/GALERKIN_CONTINUUM.md)
constructs full projected Fourier/time-polynomial residuals for
three-dimensional periodic incompressible Navier–Stokes, checks local
infinite Wiener-space contraction conditions, and certifies uniform
strong convergence of exact cubic Galerkin trajectories on the common
time horizon. It provides explicit rational tail-error bounds and
cutoff moduli without materializing the Fourier cube. Five scoped
pinned Mathlib contracts cover comparison and tail inequalities.

No fixed application-level cutoff, degree or precision ceiling is
introduced. These are sufficient local conditions with documented
analytic dependencies, not end-to-end Lean PDE proofs. General weak
compactness, global continuation and Millennium regularity remain
outstanding. New CI is pending.

## Robust Navier–Stokes continuation and global small-data research

The [continuation engine](docs/portfolio/NS_CONTINUATION.md) propagates
certified endpoint uncertainty through contiguous time slabs, proposes
adaptive shorter slabs, and checks a sufficient infinite-horizon
mean-zero small-data condition with exponential Wiener-norm decay.
It can attach a global tail to a replayed finite continuation chain.
Exact Fourier-time vorticity and integrated enstrophy balances retain
all vortex stretching and curl-residual terms. Conditional kinetic
energy and dissipation estimates and five scoped pinned Mathlib
contracts support the research path.

No fixed application-level slab count, frequency or weight ceiling
is imposed. Global results are restricted to certified small-data
conditions, not arbitrary-data regularity or singularity exclusion.
The analytic arguments are not fully refined in Lean. New CI is pending.

## Certified topology and topological gap analysis

The [certified topology foundation](docs/portfolio/CERTIFIED_TOPOLOGY.md)
checks finite specialization preorders, open sets, closure, interior,
connected components, separation, finite covers, continuous maps,
homeomorphisms, exact rational metrics and eventually periodic limits.
The seven-track TGA campaign includes a separately replayed infrastructure
gap overlay with shared dependency accounting and explicit non-promotion
of canonical Clay claims.

Four scoped Mathlib contracts cover continuity, compact images, open
preimages and filter convergence composition. General infinite-dimensional compactness, Sobolev integration,
homotopy and geometric/arithmetic cohomology integration remain future
work; the existing scoped measure/compactness and functional-analysis
modules are complementary. Python evidence is not Lean refinement;
new CI is pending. No new Millennium Prize theorem is claimed.

## Infinite-dimensional topology, homotopy and invariant transport

The [infinite topology and invariant transport engine](docs/portfolio/INFINITE_TOPOLOGY_TRANSPORT.md)
constructs quantitative nets for the countable bounded real cube,
weak-star pairing moduli for bounded moving spikes, oriented rational
simplicial cohomology pullbacks with explicit coboundary primitives,
contravariant composition, prism identities for contiguous maps, and explicit finite homotopy
equivalence witnesses with inverse induced maps.

Nine scoped pinned Mathlib contracts cover arbitrary-filter product
and weak-star convergence, Tychonoff compactness, Banach-Alaoglu, compact subsequences,
homotopy composition and abstract cochain transport. Full Python-to-Lean
refinement, general weak/Sobolev compactness, bundles and geometric
cohomology comparisons remain outstanding. Prior pinned CI passed; no prize
theorem or canonical claim promotion is asserted.

## Geometric and arithmetic cohomology, bundles and characteristic classes

The [geometric-arithmetic cohomology milestone](docs/portfolio/GEOMETRIC_ARITHMETIC_COHOMOLOGY.md)
checks finite simplicial principal cyclic covers, their transition and
gauge cocycles, sign-line first Stiefel-Whitney classes, integral Chern
classes of known split projective-product bundles, sparse polynomial
exterior calculus and affine de Rham contraction, abelian curvature,
rational simplicial cup products, finite cyclic cohomology and
continuous finite-field Galois H^1 with a scoped Kummer comparison.

Nine scoped Mathlib contracts and adversarial tests are configured for
pinned verification. The TGA overlay records supporting capabilities
and remaining gaps across all seven tracks. Smooth nonabelian bundles,
global Hodge/de Rham comparison, general etale and number-field
cohomology, and full Lean refinement remain outstanding; prior pinned CI passed. No canonical proof claim is promoted.

## Nonabelian differential geometry, Sobolev compactness and global comparison

The [nonabelian and global comparison milestone](docs/portfolio/NONABELIAN_SOBOLEV_COMPARISON.md)
checks polynomial matrix connections on trivial affine bundles,
noncommutative curvature, covariant squares, Bianchi identities, exact
polynomial gauge covariance, unnormalized Chern-Weil trace forms and
Chern-Simons transgression. It also provides periodic Sobolev and L2
time-space finite-rank approximation moduli with exact Fourier-polynomial
witnesses, and global split-torus algebraic de Rham classes, normalized
periods, cup products and monomial pullbacks.

Scoped Python evidence and nine separate pinned Lean contracts are
integrated into the seven-track TGA campaign. General smooth bundles,
quantized characteristic forms, arbitrary-domain compactness, global
projective and arithmetic comparisons and full Lean refinement remain
outstanding. New CI is pending; no canonical proof claim is promoted.

## Global differential geometry and reconstruction

The [global geometry milestone](docs/portfolio/GLOBAL_GEOMETRY.md)
adds exact Levi-Civita and curvature jets for positive polynomial
coframes, flat quotient-torus bundles from commuting holonomy, global
Fourier Hodge decomposition and elliptic estimates, explicit product
Einstein Ricci flow and a commuting-sector Yang-Mills heat flow.

The seven-track TGA records scoped evidence and open barriers; eight
separate pinned Lean contracts and adversarial Python tests are wired
into CI. These explicit models do not reconstruct arbitrary manifolds,
prove geometric compactness or solve a Millennium problem.

## Geometric compactness, singularity analysis and continuum models

The [geometric compactness milestone](docs/portfolio/GEOMETRIC_COMPACTNESS.md)
adds exact finite Gromov-Hausdorff correspondence bounds, intrinsic
flat-torus geodesics, injectivity radii, quantitative GH family nets
including collapsed axes, Type-I rescaling of explicit product Einstein
Ricci flows, and exact four-dimensional gauge curvature-energy
concentration benchmarks.

Seven scoped Lean contracts and adversarial Python tests are wired into
pinned CI. The TGA overlay records all seven tracks without claim
promotion. General Cheeger-Gromov compactness, entropy, PDE bubbling,
singularity classification and formal refinement remain outstanding.

## Concentration compactness and critical nonlinear limits

The [critical limits milestone](docs/portfolio/CRITICAL_LIMITS.md)
adds explicit tightness, vanishing and dichotomy benchmarks, weak
atomic and L2 defect measures, scale-critical R4 tensor profiles,
disjoint bubble energies and cumulative energy witnesses, conditional
uniform integrability/Vitali moduli and nonlinear power convergence.

Seven scoped Lean contracts and adversarial regressions are integrated
with pinned CI and the seven-track gap overlay. General concentration
compactness extraction, PDE epsilon-regularity, energy quantization
and end-to-end Lean refinement remain outstanding. No canonical proof
claim is promoted.

## Scale-critical Navier–Stokes and frequency concentration

The [critical-space engine](docs/portfolio/NS_CRITICAL.md) implements
exact homogeneous Fourier norms, integer dilation identities, a
scale-invariant strict small-data condition, uniform-in-cutoff dissipation,
full nonlinear critical majorants and symbolic higher-order Gronwall bounds.
It integrates velocity and vorticity upper bounds on replayed continuation
prefixes. The documented continuum argument uses uniform higher-order
estimates and compactness.
The [concentration engine](docs/portfolio/NS_CONCENTRATION.md) adds
exact sparse dyadic shells, minimal instantaneous critical-tail cutoffs,
conditional high-frequency absorption estimates allowing large low modes,
and uniform high-tail bounds on certified mild-solution prefixes.
Eight scoped Mathlib inequality contracts support these two engines.

The high-tail hypothesis must hold over the whole proposed interval;
an initial spectrum alone is not evidence of singularity exclusion.
The documented necessary concentration condition for finite-time blowup
is not an end-to-end Lean proof or a proof of arbitrary-data regularity.
The critical-space diagnostics do not formally establish Prodi–Serrin or
vorticity continuation theorems.
No fixed application-level cutoff or derivative-order ceiling is
introduced. New CI and full formal refinement remain outstanding.

## Navier–Stokes spectral energy cascade and dynamic critical tails

The [spectral cascade engine](docs/portfolio/NS_CASCADE.md) computes
exact signed dyadic-shell transfers, checks antisymmetry and full
residual-aware energy balances, and bounds integrated continuum
flux using replayed robust continuation uncertainty. Dynamic
critical-tail comparison tests sufficient finite-time or invariant
barrier inequalities, with energy-derived default bounds and
explicitly labeled tighter unverified hypotheses. Five scoped
Mathlib contracts support the scalar inequalities.

There is no fixed frequency, time-polynomial degree or cutoff
ceiling. These are sufficient conditions and finite-interval
diagnostics, not a proof of arbitrary-data cascade suppression.
The analytic dependencies are documented rather than fully
kernel refined. New CI confirmation is pending.

## Navier–Stokes multiscale rescaling and periodic recurrence

The [multiscale engine](docs/portfolio/NS_MULTISCALE.md) verifies
exact integer parabolic rescaling of Fourier-time residuals, integrated
energy and flux balances, and critical tails at paired cutoffs. It
transports order-zero robust continuation chains with scaled uncertainty
and unchanged contraction factors. Replayable fixed-torus recurrence
tests use quantitative energy and geometric mismatch gaps to exclude
specified amplified profiles. Five scoped Mathlib contracts cover
the scalar scaling and comparison inequalities.

No fixed application-level covering factor, frequency, degree or
cutoff ceiling is imposed. Fixed-torus integer coverings are distinct
from localized Euclidean blowup zooms; general self-similar profile
analysis and arbitrary-data singularity exclusion remain outstanding.
The analytic dependencies are not fully refined in Lean. New CI is pending.

## Euclidean local energy and backward self-similar profiles

The [localized profile engine](docs/portfolio/NS_LOCALIZED.md) checks
exact pressure-aware localized energy balances for divergence-free
Euclidean spacetime polynomials, arbitrary rational parabolic zooms
around rational centers, and backward self-similar profile residuals
and drift-aware energy identities. It distinguishes exact ancient
polynomial fields from nonzero-residual candidates and checks
restricted integrability and compact-support profile obstructions.
Five scoped Mathlib contracts support the arithmetic.

Unlike integer coverings of the torus, Euclidean local energy and
integrated dissipation scale by the inverse zoom factor. No fixed
application-level polynomial degree or zoom precision ceiling is
imposed. General ancient solutions, weak local energy inequalities,
epsilon regularity and full formal refinement remain outstanding.
New CI is pending.

## Navier–Stokes epsilon-regularity quantities and partial regularity

The [partial regularity engine](docs/portfolio/NS_PARTIAL_REGULARITY.md)
normalizes Euclidean polynomial fields to viscosity-one parabolic
cylinders, computes exact cube majorants for the classical local
velocity, pressure and dissipation quantities, and performs outward
dyadic square and fourth root enclosure. It supports conditional
epsilon comparisons with explicit suitability and threshold premises,
optional comparison error hypotheses, and disjoint equal-scale
dissipation mass counts. Five scoped Mathlib contracts support
the arithmetic.

No fixed application-level degree, radius, precision or count ceiling
is imposed. The supplied epsilon is not a proven universal constant,
and finite-cell counts are not singular-set dimension estimates.
General weak solution comparison, epsilon regularity and partial
regularity theorems are not fully formalized. New CI is pending.

## Navier–Stokes pressure decomposition and local energy decay

The [pressure and decay engine](docs/portfolio/NS_PRESSURE_DECAY.md)
constructs exact polynomial pressure Poisson particular solutions,
checks harmonic remainders and pressure defects, and certifies
nested spatial pressure oscillation bounds and residual-aware
interior energy estimates. It also supports symbolic geometric
excess iteration under explicit recurrence hypotheses and uniform
all-center Campanato oscillation bounds for smooth polynomials.
Five scoped Mathlib contracts include all-level scalar induction.

No fixed application-level degree, precision or iteration ceiling
is introduced. General rough-pressure estimates, nonlinear excess
contraction, Campanato embedding and epsilon regularity for suitable
weak solutions remain outstanding. New CI is pending.

## Periodic singular multipliers and nonlocal pressure

The [nonlocal pressure engine](docs/portfolio/NS_NONLOCAL_PRESSURE.md)
implements exact double Riesz Fourier multipliers, L2 and Sobolev
contraction bounds, full zero-mean pressure reconstruction with
Poisson and momentum-residual checks, high-frequency localization
commutators and pressure-error estimates on replayed continuation
prefixes. Five scoped Mathlib contracts support the arithmetic.
No fixed application-level frequency, degree, order or cutoff
ceiling is imposed. General Lp Calderón–Zygmund constants, Euclidean
localization, weak pressure compactness and end-to-end Lean
refinement remain outstanding. New CI is pending.

## Weak pressure compactness and nonlinear continuum limits

The [weak compactness engine](docs/portfolio/NS_WEAK_COMPACTNESS.md)
computes uniform exact-Galerkin energy and negative-Sobolev time
derivative budgets, symbolic finite-dimensional spacetime
approximation dimensions, exact time-cell projections and
nonlinear tensor/pressure stability estimates. It checks
distributional momentum pairings and documents the strong-L2
compactness argument for classical periodic weak existence.
Five scoped Mathlib contracts support the arithmetic.

No fixed application-level cutoff, time-cell count, degree or
precision ceiling is imposed. The full weak existence argument
is not kernel refined, and general local energy defect passage
and suitability remain outstanding. New CI is pending.

## Suitable weak solution research and local energy passage

The [weighted local energy engine](docs/portfolio/NS_SUITABLE_ENERGY.md)
checks exact periodic pressure-aware energy identities for squared
real cutoff polynomials, resolves and bounds discarded Galerkin
residual work, verifies weighted dissipation dual minorants, and
computes conditional strong-L3 interpolation and pairwise cubic and
pressure-flux error bounds. Five scoped Mathlib contracts cover
weighted comparison and limit-passage bookkeeping.

No fixed application-level frequency, degree, precision or test-count
ceiling is imposed. General suitability still requires independent
proof of pressure integrability and vanishing local approximation
defects. The conditional analytic limit argument is not fully
kernel refined. New CI is pending.

## Divergence-preserving mollified evolution and suitable approximation

The [mollified evolution engine](docs/portfolio/NS_MOLLIFIED.md)
implements exact rational resolvent smoothing, projected ODE Taylor
proposals, mixed-advection pressure reconstruction and local energy
balances. It derives a quantitative inverse-cutoff local defect bound
for exact regularized Galerkin trajectories at fixed regularization,
and a vanishing smoothing error under uniform energy budgets. The
documented ordered limits connect these estimates to the classical
periodic suitable weak existence argument, with explicit analytic
dependencies. Five scoped Mathlib contracts cover scalar estimates.

No fixed application-level degree, frequency, cutoff or regularization
resolution ceiling is imposed. General Sobolev and Lp pressure
theorems, infinite limit extraction and full formal refinement remain
outstanding. New CI is pending.

## Relative energy, weak–strong uniqueness and stability

The [relative energy engine](docs/portfolio/NS_RELATIVE_ENERGY.md)
checks exact Fourier-time relative energy balances and full residual
comparisons, with symbolic Gronwall envelopes for energy distance and
accumulated dissipation. It replays successful order-one-or-higher
continuation prefixes for weak–strong stability and uses the strict
critical small-data certificate for uniform global comparison.
Five scoped Mathlib contracts support the scalar inequalities.

Weak comparison requires a Leray–Hopf competitor and the documented
strong-reference argument. Failed slabs never extend coverage;
inconclusive small-data criteria do not imply nonuniqueness.
No fixed application-level degree, frequency, chain length or
exponent ceiling is imposed. General large-data uniqueness and
end-to-end formal refinement remain outstanding. New CI is pending.

## Adaptive global regularity and continuation strategy search

The [adaptive strategy engine](docs/portfolio/NS_STRATEGY.md)
uses a transactional SQLite FIFO frontier to explore continuation
prefixes fairly across Taylor degrees, dyadic time shrinkage and
radius choices. It replays each admitted prefix, checks the initial
critical and endpoint Wiener global criteria, and composes finite
prefix pressure, cascade, concentration and relative energy evidence.
Five scoped Mathlib contracts support the continuation arithmetic.

There is no fixed application-level search-depth, candidate-count
or degree ceiling. A caller budget pauses the search; failure to
find a sufficient criterion is inconclusive. Global criteria remain
restricted to their documented hypotheses, and full formal PDE
refinement remains outstanding. New CI is pending.

## Counterexample-guided critical criterion synthesis

The [criterion synthesis engine](docs/portfolio/NS_CRITERION_SYNTHESIS.md)
decides rational universal Leray column constants by a sum-of-squares
identity, constructs exact integer-frequency counterexamples to invalid
bounds, and lazily refines the optimal constant without a precision cap.
It combines the sharp diffusion comparison with a synthesized strict
critical absorption margin, extending the conservative initial small-data
route from nu/9 to a limiting threshold nu/(3 C_*), where
C_*=(1+sqrt(3))/2. The adaptive continuation engine replays this new
route and preserves legacy v1 certificate verification.

Template obstructions do not imply fluid singularities. The global
smoothness implication uses the documented critical Galerkin argument,
not an end-to-end kernel refinement. Five scoped Mathlib contracts
support universal algebra; new CI is pending. Arbitrary-data regularity
and general Euclidean criteria remain outstanding.

## Direction-adapted quadratic Fourier norms

The [anisotropic norm engine](docs/portfolio/NS_ANISOTROPIC.md)
detects exact invariant frequency planes and collinear support,
constructs positive definite rational coefficient metrics, and
couples the Euclidean divergence, Leray and diffusion symbols.
It selects a positive normal weight to accommodate arbitrarily
large passive components when the active critical norm is small,
and provides an exact heat-evolution route for collinear data.
Radical enclosures refine lazily without a fixed precision ceiling.
The opt-in directional strategy wrapper preserves legacy replay.

Six scoped Mathlib contracts support the projection and metric
algebra. The smooth continuum argument is documented rather than
fully kernel refined. General full-rank anisotropic optimization
and arbitrary-data global regularity remain outstanding. New CI
is pending.

## Nonlinear interaction geometry and invariant spectral spans

The [interaction geometry engine](docs/portfolio/NS_INTERACTION_GEOMETRY.md)
checks polarized projected Fourier interactions against the rotational
identity, encloses helical energies and constructs exact helical
components when the frequency length is rational. It groups nonlinear
heat-orbit interactions by exact decay rate, distinguishing instantaneous
cancellation from an exact global heat solution. It also checks arbitrary
finite real spectral spans for full linear and polarized quadratic
closure, with exact sparse rational coordinates and a lazy independent
residual expansion. An opt-in strategy wrapper adds the exact heat and
initial shell-span routes without modifying legacy certificates.

The global invariant-ODE implication uses the documented energy
argument. Six scoped Mathlib contracts support the algebra. No fixed
application-level amplitude, frequency, precision or span dimension
ceiling is imposed. General near-invariant stability and arbitrary-data
global regularity remain outstanding. New CI is pending.

## Near-invariant stability around large exact heat solutions

The [near-invariant stability engine](docs/portfolio/NS_NEAR_INVARIANT.md)
replays exact heat-orbit references, computes rational critical-distance
enclosures and integrates the reference's squared Fourier mass on the
infinite horizon. A strict perturbation barrier yields global smoothness
under the documented Galerkin limit argument, including neighborhoods
of large-amplitude exact periodic flows. Exponential growth is retained
symbolically, with exact comparisons that avoid allocating enormous powers.
The reference proposer tests shell and rational helical projections;
dyadic radii and radical precision refine lazily. An opt-in strategy
wrapper preserves legacy certificates.

Six scoped Mathlib contracts support the scalar inequalities. The
analytic global implication is not fully kernel refined. No fixed
application-level amplitude, frequency, order or refinement ceiling
is imposed; finite resources remain. Arbitrary-data regularity and
general time-dependent reference stability remain outstanding.
New CI is pending.

## Time-dependent Lyapunov metrics and invariant nonlinear references

The [Lyapunov metric engine](docs/portfolio/NS_LYAPUNOV.md)
replays finite invariant nonlinear ODE closure, constructs rational
Sobolev fluctuation Gram matrices and exact PSD certificates,
and verifies cancellation of every cubic derivative coefficient.
Exponential time weights and integrated dissipation bounds give
global reference mass budgets without time sampling. The engine
checks critical perturbation barriers around these references,
including equal nonzero means, and discovers nearest L2 reference
fields by exact orthogonal projection into a supplied invariant span.
Metric orders, dyadic radii and precision refine lazily.

Six scoped Mathlib contracts support the algebra. The continuum
regularity implication is documented, not fully kernel refined.
There is no fixed application-level metric order, radius resolution,
frequency or precision ceiling. General polynomial Lyapunov synthesis,
arbitrary invariant-span discovery and arbitrary-data regularity remain
unresolved. New CI is pending.

## Polynomial Lyapunov functionals and rational SOS discovery

The [polynomial Lyapunov engine](docs/portfolio/NS_POLYNOMIAL_LYAPUNOV.md)
reconstructs the polynomial ODE on a certified invariant spectral
span, verifies exact Lie derivatives and weighted sum-of-squares
identities, and checks global or invariant-sublevel dissipation
bounds. Rational Gram search solves coefficient matching exactly
and lazily enumerates free parameters; verified PSD matrices convert
to weighted squares. Constructive higher-degree functional discovery,
rational point counterexamples and a polynomial-budget critical
perturbation route extend the quadratic metric engine.

Seven regression cases and six scoped Mathlib contracts support
the implementation. No fixed application-level polynomial degree,
Gram search height or dimension ceiling is imposed. General SOS
feasibility may not terminate; failed certificates do not establish
negativity. The analytic continuum implications are documented,
not fully kernel refined. Arbitrary-data regularity remains
unresolved. New CI is pending.

## Semialgebraic proof discovery and coupled invariant regions

The [semialgebraic certificate engine](docs/portfolio/NS_SEMIALGEBRAIC.md)
checks exact rational preordering and ideal identities, PSD Gram
blocks, algebraic infeasibility witnesses and certified optimization
bounds. It dovetails proof degrees and rational free parameters
and verifies coupled polynomial invariant regions of replayed
finite spectral ODEs, with constrained Lyapunov dissipation budgets.
Seven regression cases and six scoped Mathlib contracts are included.

There is no fixed application-level degree or search-height ceiling.
The rational search is not a complete real-algebraic decision
procedure. Coupled barrier and continuum arguments are documented,
not fully kernel refined. Arbitrary-data regularity remains
unresolved. New CI is pending.

## Real algebraic root isolation and univariate quantifier elimination

The [real algebraic engine](docs/portfolio/REAL_ALGEBRAIC_QE.md)
uses rational polynomial GCDs, squarefree root unions, Sturm
isolation and exact sign-invariant cells to decide parameter-free
single-real-variable quantified formulas. It supports irrational
algebraic witnesses, strict inequalities and Boolean combinations,
and independently replays supplied root covers. A univariate
semialgebraic adapter decides constrained positivity without
requiring SOS feasibility or rational counterexamples.

Seven regression cases and six scoped Mathlib contracts are included.
There is no fixed application-level degree, coefficient size or
precision ceiling. The classical Sturm and cell arguments are
documented, not fully kernel refined. Multivariate quantifier
elimination and arbitrary-data regularity remain outstanding.
New CI is pending.

## Bivariate cylindrical algebraic decomposition

The [bivariate CAD engine](docs/portfolio/BIVARIATE_CAD.md)
projects exact rational-function Euclidean operations and resultants
onto the outer real variable, then lifts over rational and algebraic
base samples using ordered exact field arithmetic and Sturm counts.
It handles degree drops and nullification at exceptional base roots,
all four two-variable quantifier combinations, and constrained
nonnegativity with algebraic counterexamples. The verifier replays
supplied base and fiber root covers.

Seven regression cases and six scoped Mathlib contracts are included.
No fixed application-level degree, coefficient size or precision cap
is imposed. The classical projection and lifting argument is documented,
not fully kernel refined. General higher-dimensional CAD, free
parameters and continuum PDE integration remain outstanding.
New CI is pending.

## Recursive real algebraic decomposition

The [recursive CAD engine](docs/portfolio/RECURSIVE_REAL_CAD.md)
projects coefficient and symmetric Bezout rank indicators for
individual polynomials and pair products, including possible degree
drops. It lifts at nested exact algebraic sample fields, handles
nullification on positive-dimensional base cells, and evaluates
closed rational polynomial sentences with arbitrary finite quantifier
sequences. Flat stack certificates support independent root-cover
and sign replay. The semialgebraic adapter extends constrained
nonnegativity decisions to arbitrary finite coordinate dimension.

Seven regression cases and six scoped Mathlib contracts are included.
There is no fixed application-level dimension, degree or precision
ceiling. Projection growth, field nesting and finite resources
remain costs. Classical CAD soundness is documented rather than
fully kernel refined. Free-parameter output formulas and PDE
integration remain outstanding. New CI is pending.

## Nonlinear PDE energy methods and regularity

The [PDE energy milestone](docs/portfolio/PDE_ENERGY_REGULARITY.md)
adds full Fourier-time local energy identities with pressure and
residual work, an independent periodic H1 small-data continuation
criterion, conditional endpoint Serrin and relative-energy estimates,
exact Fourier Sobolev interpolation, and commuting-sector Yang-Mills
energy dissipation.

Three engines, ten regression methods and seven scoped Lean contracts
are wired into pinned CI and the seven-track gap overlay. Classical
local existence and continuation remain stated dependencies; arbitrary
large-data regularity, suitable weak solution partial regularity,
general gauge flow and full formal refinement remain outstanding.
No canonical claim is promoted.

## Scale-critical PDE analysis and harmonic analysis

The [scale-critical milestone](docs/portfolio/SCALE_CRITICAL.md)
adds sharp dyadic Fourier block energies, exact rational enclosures
for the homogeneous half-order Sobolev norm, shell interactions and
commutators, an independent periodic critical X^-1 small-data
contraction, and conditional vorticity-Wiener continuation with
frequency-localized residual energy balances.

Scoped Lean contracts, adversarial tests and the seven-track TGA
overlay retain explicit mathematical dependencies. Smooth multiplier
theory, general critical H1/2 existence, large-data control and full
formal refinement remain outstanding. No canonical claim is promoted.

## Spectral theory, operator states and quantum reconstruction models

The [spectral quantum milestone](docs/portfolio/SPECTRAL_QUANTUM.md)
adds exact spectral resolution of finite symmetric blocks with growing
unbounded diagonal tails, compact-resolvent approximation moduli,
spectral counting and heat trace bounds, finite matrix state/GNS
quotients, positive transfer Hamiltonian gap and connected correlation
bounds, and finite reflection Gram certificates.

Scoped Lean contracts and adversarial regressions are integrated into
pinned CI and all seven TGA tracks. Full Osterwalder-Schrader
reconstruction, interacting continuum Yang-Mills, zeta-zero spectral
correspondence and end-to-end refinement remain outstanding.

## Euclidean quantum fields, gauge measures and continuum scaling

The [Euclidean gauge milestone](docs/portfolio/EUCLIDEAN_GAUGE.md)
adds exact stationary Gaussian Wick moments and reflected polynomial
Gram matrices, an open planar Z2 gauge probability measure with Wilson
area identities and exact block decimation, and quantitative scaling
limits for scalar OU Schwinger moments and planar Wilson expectations.
The free OU Hermite spectrum provides an explicit physical-gap model.

Scoped Lean contracts, adversarial regressions and seven-track TGA
integration distinguish these models from interacting four-dimensional
nonabelian Yang-Mills and full Osterwalder-Schrader reconstruction.
No canonical claim is promoted.

## Nonabelian compact-group Haar measures and strong-coupling analysis

The [nonabelian Haar milestone](docs/portfolio/NONABELIAN_HAAR.md)
adds exact SU(2)/SU(3) character arithmetic, positive central Haar
densities, open planar nonabelian quantum gauge measures, rectangular
Wilson character laws, block convolution, compact-group Markov
reflection Gram and spectral benchmarks, and volume-uniform
strong-coupling polymer and Dobrushin correlation majorants.

The scaling obstruction distinguishes fixed strong-coupling lattice
decay from finite physical continuum tension. Scoped Lean contracts
and regressions retain explicit representation-theoretic and
cluster/comparison theorem dependencies. Weak-coupling continuum
control, full OS reconstruction and interacting physical mass gap
remain open. No canonical claim is promoted.

## Compact heat-kernel weak-coupling and multiscale benchmarks

The [weak-coupling milestone](docs/portfolio/WEAK_COUPLING.md)
adds SU(2)/SU(3) Casimir multipliers and certified heat-trace tails,
near-identity concentration, exact planar heat-kernel area refinement,
conditional representation-sector universality, compact Markov gap
and a rational one-loop running-coupling benchmark. These explicit
models overcome the earlier planar character-envelope obstruction,
not the four-dimensional interacting Yang-Mills continuum gap.
No canonical claim is promoted.

## Projective probability and continuum reflection-limit models

The [projective reconstruction milestone](docs/portfolio/PROJECTIVE_OS.md)
adds finite cylinder consistency, all-level finite-alphabet Markov
families, white-noise compact containment and mean-square distribution
limits, exact reflection Gram quotients and conditional gap-form
passage to limits, with an explicit infinite diagonal spectral model.
These are scoped constructive benchmarks, not full relativistic
Osterwalder-Schrader reconstruction. No canonical claim is promoted.

## Analytic zeta and spectral correspondence benchmarks

The [analytic zeta milestone](docs/portfolio/ANALYTIC_ZETA.md)
adds uniform regularized-zeta rectangle enclosures beyond point
evaluation, adaptive rational contour winding and argument-principle
counts, finite Euler products and prime-power logarithmic derivative
tails, a rigorous enclosure of the actual first Li coefficient,
and synthetic even spectral determinant certificates.

The analytic remainder and argument-principle theorems are documented
dependencies. Bounded counts and first-coefficient positivity do not
prove RH; the synthetic determinant is not xi. No canonical claim
is promoted.

## Completed zeta, theta Mellin reconstruction and spectral positivity

The [completed xi milestone](docs/portfolio/COMPLETED_XI.md) adds
Jacobi theta and positive-real Gamma intervals, rational Taylor
quadrature for the entire theta Mellin representation of xi,
functional symmetry, actual critical-line sign-change tests, a
second Li coefficient enclosure and a synthetic trace-class
determinant with explicit tail bounds. Classical analytic theorems
remain dependencies. A sign change does not certify uniqueness
or a complete zero census, and finite Li positivity is not RH.
No canonical claim is promoted.

## Zero distribution and smoothed prime-zero formulas

The [zero distribution milestone](docs/portfolio/ZERO_DISTRIBUTION.md)
adds local Rouche isolation of actual xi zeros, disjoint disk versus
contour census comparison, smoothed Chebyshev explicit-formula
conditional error budgets, exact finite Weil-type spectral tests
and actual third Li coefficient enclosures. Local counts and
conditional formula comparisons do not establish a global census
or universal positivity. No canonical claim is promoted.

## Split elliptic descent and actual central L-function certificates

The [arithmetic descent milestone](docs/portfolio/ARITHMETIC_DESCENT.md)
adds split rational 2-descent squareclass bounds and finite necessary
local sieves, closed torsion subgroup saturation, Frobenius extension
counts, and rigorous central L-values or first derivatives for odd
squarefree congruent-number curves using classical modularity and
conductor/root-number formulas. Independent algebraic and analytic
rank computations can agree in explicit cases. Full Selmer and Sha
computation, the refined leading coefficient formula and general BSD
remain open. No canonical claim is promoted.

## Canonical heights and refined BSD invariant comparison

The [refined BSD milestone](docs/portfolio/REFINED_BSD.md) adds
canonical x-height intervals and height-pairing determinants,
finite rank-one generator saturation, AGM real periods, restricted
Tate local invariants, conditional Sha[2] upper bounds and a
leading-term quotient with explicit saturation and torsion gates.
The quotient is a conditional Sha order prediction, not an actual
Sha order certificate. No canonical claim is promoted.

## Local Galois representations, modular Hecke and p-adic measures

The [modular Iwasawa milestone](docs/portfolio/MODULAR_IWASAWA.md)
adds local elliptic Frobenius conjugacy-class certificates with
explicit repeated-root ambiguity, independent eta-product twists
and finite Hecke identities, a bounded regularized Bernoulli measure
with compatible Amice moments, and finite polynomial Iwasawa
invariants. It does not identify the Bernoulli measure with an
elliptic-curve p-adic L-function or establish global Galois/Selmer
module comparison. No canonical claim is promoted.

## Scheme localization, projective Cech and Chow-Lefschetz models

The [scheme Hodge milestone](docs/portfolio/SCHEME_HODGE.md)
adds principal-open localization and ideal saturation via verified
Groebner elimination, standard projective charts, monomial Cech
complexes and line bundle cohomology on projective space, plus
intersection, hard Lefschetz and signed primitive pairing certificates
in known projective-product Chow rings. General Hodge class realization
remains open. No canonical claim is promoted.

## Derived complexes, spectral sequences and Chow correspondences

The [derived motives milestone](docs/portfolio/DERIVED_MOTIVES.md)
adds exact mapping cones and induced cohomology ranks, signed
tensor total complexes, finite filtered spectral sequence pages
and differentials by quotient arithmetic, explicit Chow cycle
realization and composition, and Tate idempotent projectors on
projective products. General derived sheaves, motives and Hodge
class realization remain open. No canonical claim is promoted.

## Hodge filtrations, algebraic K0 and elliptic period comparison

The [Hodge periods milestone](docs/portfolio/HODGE_PERIODS.md)
adds rational mixed Tate flags and strict morphism checks,
projective-product integral K0 and independent Riemann-Roch
arithmetic, square-lattice elliptic period matrices and explicit
divisor-product realization of rational Hodge classes on powers
of the same CM elliptic curve (up to three factors). These are
known mathematical families, not a general comparison theorem or
a new case of the Hodge conjecture. No canonical claim is promoted.

## Symbolic parameter elimination and quantified strategies

The [parameter QE engine](docs/portfolio/PARAMETER_REAL_QE.md)
extends recursive CAD with derivative-closed projection at free
coordinate levels, extracts exact rational polynomial DNF descriptions
of true and false parameter regions, and records cell-index witness
and counterstrategy selectors. Exact rational parameter specialization
produces fresh algebraic sample choices and replayable closed CAD.
The earlier closed-sentence certificate version remains unchanged.

Six regression cases and six scoped Mathlib contracts are included.
No fixed application-level dimension, quantifier length, degree or
precision ceiling is imposed; additional projection and finite
resources remain costs. Full CAD and derivative-sign correctness
are documented rather than kernel refined. Persistent checkpoints,
general symbolic witness expressions and theorem/PDE integration
remain outstanding. New CI is pending.

## Constructive real algebraic witness strategies

The [constructive strategy engine](docs/portfolio/CONSTRUCTIVE_REAL_STRATEGIES.md)
replays parameter-QE certificates and executes dependent root and
sector selectors at actual rational or algebraic coordinates.
It accepts exact algebraic parameters and opponent moves, uses
Sturm variations to locate their cells, reconstructs specialized
witnesses and counterwitnesses, and checks terminal signs against
the original formula. Portable partial plays can be replayed and
resumed with additional opponent moves.

Six regression cases and six scoped Mathlib contracts are included.
No fixed application-level dimension, quantifier length, degree or
precision ceiling is introduced. Full CAD and Sturm soundness are
documented rather than kernel refined; new CI is pending. Persistent
partial CAD construction and theorem/PDE integration remain outstanding.

## Persistent real algebraic decomposition

The [persistent CAD engine](docs/portfolio/PERSISTENT_REAL_CAD.md)
stores projection levels and fiber stacks in a recoverable SQLite
frontier. Local workers use expiring leases and fenced publication,
with atomic child-task insertion. Reopening preserves completed work;
closed and parameterized certificates are assembled and independently
replayed before admission. A CLI exposes step, work, status and
certificate operations.

Six regression cases and six scoped Mathlib contracts are included.
No fixed application-level task or search-step ceiling is introduced.
Interrupted individual tasks may need recomputation. Cross-host
execution, fine-grained isolation checkpoints and automatic theorem
memory admission remain outstanding. New CI is pending.

## Portable distributed CAD evidence and research memory

The [distributed CAD engine](docs/portfolio/DISTRIBUTED_CAD.md)
exports content-addressed mathematical task packages for independent
workers, replays contributions against coordinator-owned dependencies,
and supports lease renewal and portable interval-level Sturm isolation
checkpoints. Replayed closed and parameter CAD evidence can be stored
and exchanged alongside existing theorem memory, with optional
independently replayed kernel-theorem context bundles. CAD evidence
remains explicitly domain-replayed, not kernel-checked.

Six regression cases and six scoped Mathlib contracts are included.
There is no fixed application-level task, isolation-step or record
ceiling. Authenticated transport, projection-internal checkpoints and
automatic CAD-to-Lean proof translation remain outstanding. New CI
is pending.

## Kernel-checked algebraic certificate translation

The [algebraic proof translator](docs/portfolio/KERNEL_ALGEBRAIC.md)
converts replayed rational preordering certificates into exact
universally quantified real polynomial implications and generated
Mathlib proofs. It checks weighted-square positivity, constraint
products and the target polynomial identity through the pinned
kernel before theorem-memory admission, preserving portable recipe
replay. Individual Sturm recurrence identities and rational endpoint
signs translate to separate checked theorem obligations.

Four ordinary regression cases and two actual-kernel integration
cases are included; new CI is pending. No fixed application-level
degree, dimension or chain-length ceiling is introduced, but proof
size and kernel resources remain constraints. Full Sturm root-count
soundness, CAD truth translation, explicit proof-term composition
and continuum PDE refinement remain outstanding.

## Proof-producing real-root isolation

The [root-cover proof generator](docs/portfolio/KERNEL_ROOT_COVER.md)
uses Sturm isolation to propose intervals and generates independent
Lean proofs of repeated-root set equivalence, strict Bernstein signs
on gaps and rays, root existence by continuity and the intermediate
value theorem, and uniqueness by polynomial divided differences.
The root_cover recipe targets exact real root-cover propositions
or root-existence decisions and admits them only after pinned
kernel verification. Portable theorem replay is preserved.

Five ordinary regressions and one actual-kernel integration test
are included; new CI is pending. No fixed application-level degree,
root-count or refinement ceiling is introduced, but finite resources
remain constraints. General Sturm variation formalization, arbitrary
Boolean sign-formula translation and recursive CAD kernel refinement
remain outstanding.

## Proof-producing univariate quantifier elimination

The [univariate proof generator](docs/portfolio/KERNEL_UNIVARIATE_QE.md)
extends root-cover evidence to closed existential and universal
rational polynomial sign formulas. It generates exact factor
identities, strict Bernstein signs at isolated roots, root-free
sector sign proofs by continuity, and exhaustive or witnessed
Boolean decisions. The reviewed univariate_qe recipe binds the
original mathematical proposition and requires pinned kernel
verification before portable theorem-memory admission.

Four ordinary regression methods and one actual-kernel integration
method are included, with an independent pinned CI job. New CI is
pending. No fixed application-level degree, root-count or refinement
ceiling is imposed; finite computational and proof resources remain.
Multivariate and parameterized QE kernel translation remain outstanding.

## Proof-producing multivariate implications and polynomial witnesses

The [polynomial witness proof generator](docs/portfolio/KERNEL_PARAMETER_WITNESSES.md)
translates arbitrary finite-dimensional DNF implication obligations
into exact rational preordering refutations, including inverse-variable
encodings of strict inequalities and disequalities. It certifies
proposed parameterized existential equivalences using a forward
implication and a polynomial witness tuple for each guard clause.
The polynomial_witness recipe binds the original proposition to
generated Lean proofs and requires pinned kernel replay for portable
theorem-memory admission.

Four ordinary regression methods and one actual-kernel integration
method are included, with independent CI. New CI remains pending.
No fixed application-level dimension, degree or branch-count ceiling
is introduced; certificate search need not terminate. General CAD
kernel refinement, automatic guard/witness discovery, algebraic
witness functions and alternating quantified proofs remain outstanding.

## Autonomous dependent polynomial strategy synthesis

The [dependent strategy engine](docs/portfolio/KERNEL_DEPENDENT_STRATEGIES.md)
constructs guarded positive and negative strategies for arbitrary
finite alternating real quantifier sequences, with polynomial moves
depending only on free parameters and earlier opponent coordinates.
It extracts equality-derived witness proposals, dovetails rational
polynomial tables and terminal refutation searches, and generates
exact Lean proof recipes for the original quantified proposition
or negated suffix. The dependent_strategy recipe requires pinned
kernel replay before portable theorem-memory admission.

Five ordinary regression methods and one actual-kernel integration
method are included, with independent CI. New CI remains pending.
No fixed application-level quantifier length, degree or coefficient
height ceiling is imposed. Search need not terminate. General algebraic
root witnesses, automatic guard discovery, persistent strategy search
and full CAD kernel refinement remain outstanding.

## Autonomous implicit algebraic root strategy synthesis

The [implicit root strategy engine](docs/portfolio/KERNEL_IMPLICIT_ROOT_STRATEGIES.md)
extends dependent polynomial moves with square roots and bracketed
roots of arbitrary rational polynomials. It proves move totality
from the actual earlier graph constraints and terminal correctness
for every permitted root choice, generating Lean proofs via
ordered-field arithmetic, square-root identities, continuity and
the intermediate value theorem. Automatic candidate synthesis
interleaves rational move descriptors and certificate search;
replayed parameter CAD supplies guard suggestions. The
implicit_root_strategy recipe requires pinned kernel replay.

Five ordinary regression methods and one actual-kernel integration
method are included, with independent CI. New CI remains pending.
No fixed application-level degree, quantifier count, coefficient
height or bracket magnitude ceiling is introduced. Search may not
terminate. General canonical algebraic choice, kernel-certified
parameter partitions and full CAD refinement remain outstanding.

## Complete proof-producing parameter partitions

The [parameter partition engine](docs/portfolio/KERNEL_PARAMETER_PARTITIONS.md)
combines independently generated positive and negative implicit root
strategies, coverage refutations and pairwise region disjointness
proofs into an exact quantified equivalence for each truth class.
Replayed CAD can propose regions, but every region and partition
condition needs separate proof evidence. A durable SQLite synthesis
frontier preserves completed regional proofs and reconstructs
unfinished search iterators by deterministic event replay.
The parameter_partition recipe requires pinned kernel replay.

Six ordinary regression methods and one actual-kernel integration
method are included, with independent CI. A constant-target
preordering rewrite error found in #465's kernel run has been
corrected in that branch and this branch; replay is still pending.
No fixed application-level region or degree ceiling is introduced.
Search need not terminate; full CAD refinement and fine-grained
serialized synthesis continuation remain outstanding.

## Composable generated kernel proofs and persistent conjecture exploration

The [kernel composition engine](docs/portfolio/KERNEL_COMPOSITION.md)
extends explicit-term theorem memory with reviewed generated and tactic
proof composition. It regenerates the exact dependency DAG as named
local proofs, supports application, specialization, proof constructors,
equality reasoning and structural extraction of reusable conjunction
and equivalence lemmas, and requires pinned kernel verification.
A durable conjecture agenda enumerates same-profile theorem snapshots
and reviewed derivation tactics using a persistent combination cursor.

Five ordinary regression methods and one actual-kernel integration
method are included, with independent CI. New CI is pending. No fixed
application-level dependency depth, record or subset-size ceiling is
introduced. Finite search snapshots can remain unresolved; proof
elaboration and replay remain costs. General semantic lemma discovery,
cross-profile composition and full CAD refinement remain outstanding.

## Autonomous structural mathematical theory formation

The [autonomous theory laboratory](docs/portfolio/AUTONOMOUS_KERNEL_THEORY.md)
generates conjectures by scoped anti-unification of replayed theorem
pairs, deduplicates them by alpha-aware syntax, and proposes reusable
lambda predicates. It persists pair generation and conjecture exploration,
alternates proof attempts with exact natural/rational counterexample
probes, and proposes order-guard refinements after independently checked
refutations. Proved conjectures feed back into the theorem-pair frontier.
A reviewed counterexample composition rule requires pinned kernel replay
of both the negated instance and the original universal negation.

Five ordinary regression methods and one actual-kernel integration
method are included, with independent CI. New CI is pending. No fixed
application-level member, pair, sample-height or refinement-count ceiling
is introduced. The structural abstraction and refinement grammars are
restricted; arbitrary semantic theory and named definition discovery,
general counterexamples and continuum PDE formalization remain open.

The [semantic theory laboratory](docs/portfolio/SEMANTIC_KERNEL_THEORY.md)
adds persistent content-addressed predicate definitions, checked unfolding
witnesses, independently proved pointwise equivalences, reviewed semantic
variants and directed Nat-to-Int/Real pullbacks. Its composition rule
replays the exact source theorem and equivalence before admitting a
transported result. The resulting theorem feeds the structural frontier.
Definition names are MathOS aliases, not global Lean declarations.
Unrestricted invariant, dependent definition and structure synthesis
remain research goals. Regression and actual-kernel CI are provided.

The [algebraic invariant laboratory](docs/portfolio/KERNEL_INVARIANT_THEORY.md)
mines operation/carrier candidates from replayed theorems, checks concrete
laws, assembles evidence-bearing algebraic structure profiles, discovers
guarded polymorphic translation invariants, and transfers them through
checked specialization and application. It enumerates all subsets of the
reviewed guard vocabulary and separately proves a homomorphism preservation
theorem. Its SQLite frontier is recoverable. Structure profiles are law
bundles, not generated Lean typeclass instances; necessary hypotheses and
general group, ring, field and vector-space synthesis remain open.

The [algebraic hierarchy laboratory](docs/portfolio/KERNEL_ALGEBRAIC_HIERARCHY.md)
constructs inherited additive-group, commutative semiring/ring, field and
regular-module law profiles. It checks reviewed morphisms, generates
abstract distributivity transport in both directions under explicit
inverse hypotheses, and schedules concrete image transfer. Independently
checked finite countermodels distinguish missing translation-invariant
hypotheses from failed proof search. Profiles are law conjunctions, not
generated Lean typeclass instances; universe levels are explicit and
the initial carrier, map and countermodel families remain reviewed.

The [categorical theory laboratory](docs/portfolio/KERNEL_CATEGORICAL_THEORY.md)
generates finite categories, functors, natural transformations and
equivalences and discovers universal cones and cocones. It checks
exact finite lookup-table propositions in pinned Lean, including
existence and uniqueness of mediating arrows, and generates abstract
dependent-hom uniqueness-up-to-isomorphism theorems for terminal,
initial, product and coproduct objects. Its finite search and abstract
proof frontier are durable; arbitrary infinite-category synthesis
and general higher-category theory remain open.

The [categorical discovery laboratory](docs/portfolio/KERNEL_CATEGORY_DISCOVERY.md)
adds reviewed function-category laws, product functor and naturality,
binary products/coproducts and dependent products with exact kernel replay.

The [universal structure laboratory](docs/portfolio/KERNEL_UNIVERSAL_STRUCTURES.md)
adds equalizers, pullbacks, dependent diagram limits, quotient colimits,
currying and covariant Yoneda element obligations with a resumable level frontier.

The [symbolic adjunction laboratory](docs/portfolio/KERNEL_TYPE_ADJUNCTIONS.md)
adds currying naturality, unit/counit triangles, reader monad and product
comonad laws, hom equivalence and abstract conditional triangle identities.

The [higher coherence laboratory](docs/portfolio/KERNEL_HIGHER_COHERENCE.md)
generates reader Kleisli and algebra morphism laws, state monad equations,
local horizontal interchange and cartesian product pentagon/triangle obligations.

The [adjunction and Yoneda laboratory](docs/portfolio/KERNEL_ADJUNCTION_THEORY.md)
discovers finite adjoint functors with unit, counit and triangle
obligations, constructs induced monads and comonads, and assembles
finite functor categories with independently checked component
dependencies. Four dependent-hom Yoneda propositions establish the
representable correspondence and presheaf evaluation/reconstruction.
The durable search is restricted to finite supplied categories and
reviewed abstract theorem families; it is not general higher-category
or universe-polymorphic declaration synthesis.

The [topos and constructive logic laboratory](docs/portfolio/KERNEL_TOPOS_LOGIC.md)
discovers finite exponential objects, subobject classifiers and equalizers,
and combines complete witness coverage into elementary topos profiles.
It independently discovers finite Heyting models and excluded-middle
countermodels, with constructive propositional and residuation proof
recipes. Exact finite goals and component dependencies are replayed in
the pinned kernel; the profiles are not generated Mathlib topos instances
or an implementation of general dependent type theory.

## Millennium Ω research assurance (proposed implementation)

The [Millennium Ω framework](docs/millennium-omega/README.md) adds seven explicit research engine adapters, six deterministic Ω agent stages, TECT research-status governance, scoped Lean 4/Coq policy examples, adversarial tests and a dedicated CI workflow. It reuses the existing seven-track MathOS probes and proof-obligation register rather than claiming new Millennium proofs.

Run `python -m remetheon.millennium_omega` for a research-only evidence packet. **The six open Millennium problems remain unproved by MathOS; Poincaré is recognized externally but has not been independently reconstructed here.** CI success is not a mathematical certification.
## RH-Ω: integrated Riemann Hypothesis research assurance

The [RH-Ω research pipeline](docs/research/RH_OMEGA.md) adds eight bounded RH checks, ten deterministic role-specific research records, Lean/Coq logical proof checks, adversarial tests, source fingerprints, and a TECT finite-to-global acceptance gate. It builds on the [existing RH proof-obligation register](docs/research/rh_proof_obligations.json) and computational experiments instead of duplicating them.

Run `python -m mathos.research.rh_omega`. **The Riemann Hypothesis remains OPEN**; finite Li coefficients, numerical Weil Grams, theta-reflection samples, and green formal-policy CI checks do not prove it.

## What exists and what remains to be established

MathOS combines implemented research components with a broader proposed mathematical framework. **Independent external validation of the broader framework is not yet established.** Local tests and synthetic examples support only the behavior and cases they actually check.

| Evidence level | Current scope | What it establishes |
|---|---|---|
| Implemented software | Core reasoning modules, agents/CLI, EFO integration, R3B reporting, TOPO406 checks, and proof dependency evaluation | Inspectable components for bounded research tasks; each requires its own tests and assumptions. |
| Local evaluation | Repository tests, synthetic proof graphs, and recorded curriculum checks | Scoped software correctness and reproducibility checks; these do not establish scientific benefit or independent replication. |
| Proposed framework | Broader integration of mathematical reasoning, topology, temporal capacity, decision analysis, and ResearchOS/TECT | A research agenda whose generality and practical benefit remain to be tested. |
| External validation | Independent reproduction, representative held-out comparisons, and real-provider acceptance remain open | No general effectiveness, comparative-superiority, or deployment-readiness claim is established by the current status. |

See [machine-readable implementation status](docs/portfolio/STATUS.json), [integration boundaries](docs/portfolio/INTEGRATION.md), and [proof review evaluation limits](docs/PROOF_REVIEW_EVALUATION.md). Software checks, empirical benefit, and deployment acceptance are separate milestones.

## Lean-first proof checks (bounded implementation)

The [Lean-first registered claim gate](docs/implementation/LEAN_FIRST.md) keeps
Python for mathematical exploration while requiring **pinned Lean 4.14.0
kernel replay, a named-theorem/expected-proposition witness, and a transitive
axiom audit** before a registered subresult can be called formally checked.
Only explicitly enrolled SAT1 subresults are currently covered; informal
statement fidelity, novelty, external review, and open-problem implications
remain unverified. Use `python -m mathos.research.lean_first inspect` to view
the registry without compiler claims, or `verify` with pinned Lean installed.

## Quick start (bounded offline example)

From a checkout of this repository, use Python 3.11 to run the deterministic linear-equation CLI:

```sh
python -m mathos.cli "2x + 5 = 13"
python -m unittest discover -s tests -p 'test_remetheon_cli.py' -v
```

The CLI is limited to supported linear equations; it does not prove arbitrary theorems. The optional model-backed paths require separate dependencies and configuration, and their generated responses are **unverified** unless independently checked. This repository does not currently advertise a built PyPI distribution.

## Publication and citation status

For the [publication-readiness checklist](docs/PUBLICATION_READINESS.md), use a specific source commit and select **either** a scoped software release **or** an academic-review/submission track. A draft `v0.1.0` GitHub Release exists but has **not** been published. It describes an earlier set of 22 arithmetic experiments and must not be represented as a release of all current `main` features without reconciling the version and scope. Author-approved citation metadata, independent replication and manuscript acceptance are not established by this repository.
## Experiments 023–050: executable research extension (not yet a published release)

The [follow-up arithmetic protocol](docs/research/EXPERIMENTS_023_050.md) adds 28 bounded conditions to the original 22. All 28 were [executed on both specified GPT-2 models](docs/research/EXPERIMENTS_023_050_RESULTS.md) on November 18, 2026, and [model revisions, metrics and artifact checksums were recorded](evidence/internal_reasoning/EXPERIMENTS_023_050_SUMMARY.json). This makes **50 numbered experiments with recorded execution**, not 50 independent scientific studies or validated mathematical reasoning. The v0.1.0 GitHub release draft is **still unpublished**, and its body has not yet been revised to include the new results.

## How a lab can evaluate MathOS

Start with one bounded task: for example, reviewing the dependencies of an AI-assisted mathematical argument. Use the existing workflow as an experimental aid, with an accountable researcher reviewing conclusions.

1. **Define the claim and comparator.** State the task, scope, baseline review process, and what would count as a useful improvement.
2. **Build a review record.** Attach the claim, source evidence, assumptions, dependency graph, counterexamples, uncertainty, and a reproducible verification method.
3. **Check software behavior.** Reproduce the relevant repository examples and tests at a pinned commit. For proof graphs, remember that route analysis does not verify statement truth or mathematical sufficiency.
4. **Freeze the evaluation protocol.** Before collecting outcomes, specify held-out cases, independently adjudicated references, reviewer assignment, sample-size rationale, success thresholds, and failure handling.
5. **Measure benefit and overhead.** Compare missed dependencies, false positives, review time, and preparation cost. Retain negative and inconclusive results; repeated runs of the same example are not independent replications.
6. **Seek independent reproduction.** Have an external team repeat the scoped evaluation with its own collection records and report. Broader claims require representative tasks and operators.

The [proof review evaluation guide](docs/PROOF_REVIEW_EVALUATION.md) provides commands, observation formats, and evidence gates. This is a proposed adoption path, not a completed lab study.

## External validation and broader evaluation tracks

The [external validation guide](docs/EXTERNAL_VALIDATION.md) defines independent-operator handoff, evidence gates, and separate evaluation contracts for mathematics, computational research, experiments, and operations. The new offline package auditor checks required study records and artifact digests; it does not establish scientific truth or operator independence. Start with the [study manifest template](validation/manifest.template.json). Real external observations and reviewed replication reports are still required.

```sh
python -m remetheon.validation /path/to/study
```

## Why MathOS?

Generating an answer is not the same as understanding or safely using it. MathOS treats each consequential conclusion as a claim that must carry its evidence, assumptions, uncertainty, limitations, and a plan for verification.

MathOS separates two kinds of checking:

- **Formal verification:** Does a proof or computation follow from the stated definitions, assumptions, and rules?
- **Empirical validation:** Does a model, forecast, or intervention correspond to observed reality and achieve its intended outcome?

Success in one category does not guarantee success in the other.

### Video: from a proof to useful knowledge

[**Watch: Terence Tao — AI Solved It. What Comes Next?**](https://www.youtube.com/shorts/4VV0-TfxOWU) · AI Signal

This clip provides context for MathOS’s emphasis on turning a result into understanding: checking correctness, explaining the method, and identifying how it can be used elsewhere.

## MathOS ×: self-improving discovery (guarded preview)

The [MathOS × discovery engine](docs/research/DISCOVERY_ENGINE.md) adds 56 explicit mathematical research questions across seven candidate frontiers, four research directions, and two depths. Offline tests calculate exact finite causal-abstraction defects and parity obstruction certificates. Human-reviewed useful/not_useful evidence updates future question priorities without modifying code or promoting mathematical claims.

```sh
python -m mathos.research.discovery --limit 8
python -m unittest discover -s tests -p 'test_discovery.py' -v
```

**Human review** guides which questions to investigate next. A reviewer can record `useful` or `not_useful` for a question, with an evidence reference, using the [feedback instructions](docs/research/DISCOVERY_ENGINE.md).

**Autonomous exploration** can proceed while a question awaits review. Run `python -m remetheonx.autonomy --output-dir artifacts/remetheonx-autonomous` to search the registered finite XOR systems for consequences and replay the resulting certificates. The [finite-prover workflow](.github/workflows/remetheonx-prover-ci.yml) also publishes the report. Each result applies to the specified finite system; reviewers can use it to choose a follow-up experiment.

## The MathOS reasoning loop

1. **Observe** — Gather relevant evidence about structure, capacity, dependencies, incentives, and outcomes.
2. **State the claim** — Make the hypothesis specific enough to test or refute.
3. **Expose assumptions** — Record definitions, preconditions, uncertainty, and alternative explanations.
4. **Verify** — Check derivations, calculations, logic, boundary cases, and counterexamples.
5. **Explain** — Identify the decisive mechanism in clear language.
6. **Test transfer** — Apply the method to a related problem and document where it does and does not generalize.
7. **Intervene** — When appropriate, test a bounded change with success and failure criteria defined in advance.
8. **Update** — Compare predictions with outcomes and revise the model when evidence disagrees.

## Conceptual acceptance rule

\[
\text{Useful Intelligence} = \text{Correctness} + \text{Explanation} + \text{Transfer} + \text{Feedback}
\]

This is a **conceptual design rule, not a validated numerical equation**. It expresses the dimensions MathOS expects a useful result to address.

## Framework integration

The table describes intended responsibilities in the framework; it is not a claim that every layer is fully implemented or empirically validated.

| Layer | Intended responsibility |
|---|---|
| Topological Gap Analysis Ω | Map system structure, dependencies, decision rights, bottlenecks, and missing connections. |
| DTI Ω | Represent temporal capacity, flexibility, continuity, interruptions, coordination, and recovery. |
| HedgeOps Ω | Evaluate decisions under uncertainty, incentives, economic mechanisms, risk, and execution constraints. |
| Evidence and verification | Inspect claims, calculations, assumptions, counterexamples, and source quality. |
| Arbitration | Compare disagreements by evidence quality, assumptions, uncertainty, and consequences—not by simple majority vote. |
| Reality feedback | Compare predictions and interventions with observed results; record model failures and revisions. |
| Human authority | Preserve accountable human review for consequential decisions and actions. |

## Multi-agent design principles

Each agent should return more than a conclusion. A useful result should include:

- Claim or recommendation
- Evidence and provenance
- Assumptions and definitions
- Method or decisive mechanism
- Uncertainty and confidence rationale
- Counterexamples and failure modes
- Conditions under which the result applies
- Proposed verification or validation test
- Human-review requirement, when applicable

**Do not treat multiple agents as independent confirmation when they share the same data, model, or assumptions.** Agreement is meaningful only to the extent that methods and failure modes are genuinely independent.

## Example: diagnosing a missed-deadline problem

A team repeatedly misses deadlines. “Hire another person” is a possible intervention, not yet a diagnosis.

MathOS investigates competing explanations:

- Is work blocked by approval latency?
- Are dependencies concentrated around one person or team?
- Is information arriving too late or in an unusable form?
- Is the constraint labor capacity, fragmented time, or coordination overhead?
- Would adding capacity actually change the bottleneck?

The analysis should specify evidence that distinguishes these hypotheses, predict what each intervention should change, and define how results will be measured. If approval latency is the cause, adding labor may have little effect. If insufficient execution capacity is the cause, changing approvals alone may not help.

See [`coordination-bottleneck.md`](coordination-bottleneck.md).

## Repository map

```text
MathOS/
├── LICENSE                    # Apache-2.0 text
├── README.md
├── CONTRIBUTING.md
├── docs/
│   ├── PUBLICATION_READINESS.md
│   ├── research/               # experiments, report and SAT1 review materials
│   ├── portfolio/              # scoped implementation/integration status
│   └── releases/               # release candidate notes
├── mathos/                     # core, CLI, proof review and research tools
│   └── memory/                 # verified memory and open-ended symbolic research
├── remetheonx/                    # bounded finite proof/discovery proposals
├── formal/                     # Lean proof artifacts
├── experiments/                # arithmetic and activation experiments
├── curriculum/                 # TOPO-406 exercises and evidence
├── validation/                 # offline study manifest template
├── verification/               # provenance/integrity scripts
└── tests/                      # unit and integration checks
```

## Status

**Research software with bounded legacy paths and an opt-in open-ended finite symbolic research engine.** Implemented modules include `mathos/core.py`, agents/CLI, EFO integration, R3B reporting, internal-reasoning experiments and TOPO406 verification tests. The broader mathematical framework remains a research proposal, and independent external validation is not yet established. These components are not a universal theorem prover or a validated measure of general intelligence. Numerical and operational claims require their scoped evidence and tests. See the evidence levels and lab evaluation path above.

## Roadmap

These are development and evaluation goals, not evidence of completed validation. Existing partial implementations retain their documented scope.

See the [versioned roadmap acceptance register](docs/portfolio/ROADMAP_ACCEPTANCE.v1.json) for explicit closure criteria, scoped source evidence and observed integration blockers. Run `python -m mathos.research.roadmap_acceptance` for an offline structural consistency audit; `--require-complete` checks recorded closure fields, not independent scientific validation or release authorization.

- [x] Add opt-in symbolic Boolean/GF(2) research without fixed numerical problem-size ceilings
- [x] Add resumable conjecture enumeration and arbitrary-length certified CNF transformation chains
- [x] Check generalized Lean chain and gate lemmas
- [ ] Formally refine the executable algorithms
- [x] Implement general typed mathematical obligations and a pinned Mathlib adapter (new CI pending)
- [x] Implement indexed persistent theorem memory and checked proof-term application
- [x] Implement resumable recursive logical proof decomposition and lemma discovery (new CI pending)
- [x] Implement initial quantified schema specialization and structural anti-unification (new CI pending)
- [x] Implement persistent adaptive proof-method prioritization and resumable research rounds (new CI pending)
- [x] Implement initial hierarchical theorem discovery and checked proof patterns (new CI pending)
- [x] Implement leased parallel research coordination and portable proof replay (new CI pending)
- [ ] Extend type inference, invariant discovery and general proof-pattern synthesis
- [ ] Expand Mathlib theorem coverage and specialized domain engines
- [ ] Expand scalable proof storage, external solver adapters and distributed research scheduling
- [ ] Evaluate on independent unseen advanced theorems across Millennium research domains

- [ ] Preregister a bounded lab evaluation with held-out cases and matched baselines
- [ ] Publish outcomes, preparation costs, uncertainty, and negative results
- [ ] Obtain independent external reproduction before promoting broader effectiveness claims

- [ ] Define versioned claim/evidence/result contracts
- [ ] Add unit tests for mathematical examples and deterministic calculations
- [ ] Add proof-assistant integration for suitable formal proofs
- [ ] Add evaluation datasets for explanation quality and transfer
- [ ] Add uncertainty calibration and counterexample tests
- [ ] Add experiment records for interventions and observed outcomes
- [ ] Add agent-specific interfaces and orchestration
- [ ] Add audit logs, permissions, and human approval gates
- [ ] Document security, privacy, and model/data provenance

## Licensing

The repository contains the [Apache License 2.0](LICENSE). Before republishing datasets, model artifacts or third-party materials, verify their separate terms and attribution obligations. See the [publication checklist](docs/PUBLICATION_READINESS.md).

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). Contributions should make assumptions explicit, include reproducible examples where possible, and state what evidence would falsify a claim.

## Naming and attribution

MathOS is the project name used in this repository. The proof-understanding theme is a general mathematical and engineering principle. Any references to public talks or subtitles should be cited to their original source when included in a published version.

## ResearchOS / TECT concept integration

The [ResearchOS / Topological Epistemic Control Theory technical concept paper](docs/researchos/TECT_WHITE_PAPER.md) proposes an epistemic control and assurance infrastructure for AI-generated knowledge. Read the [repository integration status](docs/researchos/INTEGRATION.md) and [machine-readable scope](docs/researchos/integration.json) for the boundary between the concept and implemented capabilities. Performance targets are research objectives, not achieved results. This documentation addition does not implement the complete ResearchOS architecture or change operational authority.

## Portfolio implementation boundary

See [current implementation and shared-core integration](docs/portfolio/INTEGRATION.md) and [machine-readable status](docs/portfolio/STATUS.json). Independent empirical reproduction and real-provider acceptance remain separate from software checks.

## Executable proof dependency and adversarial analysis

The repository includes a deterministic offline proof-planning prototype:

```sh
python -m remetheon.proof_analysis --run-tests --output-dir artifacts/proof-analysis
```

It computes inclusion-minimal completion sets for finite AND/OR dependency graphs,
cross-checks them against exhaustive Boolean evaluation, and reports seven fixed,
narrowly scoped adversarial witnesses. The reports record assumptions, limitations,
test outcomes and content hashes. **This is not a theorem prover, a certification
of a new Millennium Prize solution, or an independent external audit.**

See [the implementation guide](docs/proof-analysis/README.md),
[the mathematical review handoff](docs/proof-analysis/HANDOFF.md), and
[the verification curriculum](curriculum/proof-analysis-verification.md).

## Proof dependency evaluation

See [proof dependency and expert review evaluation](docs/PROOF_REVIEW_EVALUATION.md) for
an AND/OR route analyzer, exhaustive Boolean baseline, matched local timing/allocation
measurements, dependency coverage metrics and paired review observations. The included
example is synthetic. Comparative superiority and external validation remain unestablished.

**∞**

## Topology compatibility and curriculum

See the [repository-specific v2 curriculum](docs/portfolio/TOPOLOGY_CURRICULUM_V2.md) for topology choices, worked explanations, a graded laboratory and adoption boundaries. Run the offline answer key from this repository root:

```sh
python curriculum/lab.py --verify
```

[Expected answers](curriculum/expected.json) · [Recorded local validation](curriculum/VALIDATION.json). The guide states any existing dependency needed for the lab.

## SAT1 independent research review packet

The [Lean-checked SAT1 technical note](docs/research/papers/SAT1_FORMAL_NOTE.md)
documents an elementary all-`m` result for disjoint-factor choice-word
expansions. The package includes a [preliminary source ledger](docs/research/papers/SAT1_LITERATURE_LEDGER.v1.json),
an [unfilled independent-review protocol](docs/research/papers/SAT1_EXTERNAL_REVIEW.md),
the actual [Lean source](formal/SATSupport.lean), and digest-based evidence.

Generate a self-contained reviewer packet using:

```sh
python -m mathos.research.paper_packet --output-dir artifacts/paper
```

With pinned Lean 4.14.0 installed, add `--verify-lean` to replay the
exact limited theorem. **The manuscript is not submitted, independently
reviewed, proven novel, or a solution to P versus NP.** Passing CI
prepares a reproducible research handoff, not an accepted mathematical paper.

## Millennium research attempt 007: BSD inert-prime local-factor blind spot

[Research attempt 007](docs/research/MILLENNIUM_ATTACK_007.md) turns to the **Birch and Swinnerton-Dyer conjecture**. Two classical elliptic curves, `E1: y²=x³−x` and `E5: y²=x³−25x`, have distinct rational ranks (0 and 1, **established externally**) but identical good local point counts `#E(F_p)=p+1` for **every prime p≡3 (mod 4)**. The elementary proof pairs values of the odd cubic using the quadratic character; there are infinitely many such primes. A [pinned Lean theorem](formal/BSDInertPrimeBlindspot.lean) checks only the **conditional** odd-character cancellation and an exact E5 rational point, while [the finite-field checker](mathos/research/bsd_inert_007.py) independently enumerates finitely many good reductions. **This does not construct the elliptic L-functions, prove global ranks, establish the BSD conjecture, or claim mathematical novelty.**

## Millennium research attempt 008: finite Z2 gauge strip, not a 4D Yang–Mills mass gap

[Research attempt 008](docs/research/MILLENNIUM_ATTACK_008.md) attacks a **Yang–Mills proof-method limitation** using an exactly solvable **two-dimensional, finite abelian Z2 lattice gauge strip**. For a one-by-n open strip with relative positive plaquette weight t≥1, the exact Wilson-loop expectation is `((t−1)/(t+1))^n`, established by an all-n elementary parity-counting proof. For the explicit trajectory `a=1/k, t=k²+1`, the loop exponent per **physical long-side length** tends to zero, although each finite model has positive per-plaquette decay. The strip's physical width shrinks; the *area-normalized* decay coefficient instead approaches 2, so **neither rate is a physical spectral mass-gap conclusion**. [Pinned Lean](formal/YMZ2Strip.lean) checks single-plaquette gauge invariance and independent-parity polynomial recurrences; [exact enumeration](mathos/research/ym_z2_strip_008.py) checks finite strip configurations and correct units. **No 4D non-Abelian continuum Yang–Mills field, physical Hilbert space or mass gap is constructed.**

## Millennium research attempt 006: Hodge diagonal-cycle obstruction

[Research attempt 006](docs/research/MILLENNIUM_ATTACK_006.md) moves to the **Hodge Conjecture**. For any smooth projective curve of positive genus, its diagonal divisor in the self-product is not a rational linear combination of the two fiber divisors: the classical intersection matrix has determinant `2g`, with a discrepancy of `2g` against the two-fiber span. A [Lean theorem](formal/HodgeDiagonalIntersections.lean) verifies the conditional linear-algebra consequence for genus one and [exact rational regression](mathos/research/hodge_diagonal_006.py) audits arbitrary genus values. **Geometric intersection numbers are assumed as standard external input, not formally proved by the code.** The diagonal is already algebraic, the codimension-one Hodge case is already solved by Lefschetz, and this is **not a proof of the full Hodge conjecture or a new mathematical discovery**.

## Millennium research attempt 005: Riemann Li-positive-prefix obstruction

[Research attempt 005](docs/research/MILLENNIUM_ATTACK_005.md) turns to the **Riemann Hypothesis**. For any finite prefix length, an exact mathematical construction gives a **synthetic**, conjugation/reflection-symmetric multiset of six candidate zero locations, with four off the critical line, whose first N **Li-style** expressions are all positive. The accompanying [Lean proof](formal/LiPrefixObstruction.lean) checks an all-index Gaussian-integer congruence, and a rational-arithmetic program supplies finite-instance certificates. **These are not genuine Riemann zeta zeros or actual Li coefficients and do not prove or disprove RH.** The work establishes a limit of finite positivity checks under symmetry alone, not an analytic theorem about zeta.

## Millennium research attempt 004: general CNF arithmetization

[Research attempt 004](docs/research/MILLENNIUM_ATTACK_004.md) extends the formally checked Boolean arithmetic interpretation to **every finite signed-CNF formula**, including shared variables, negations, empty clauses, and contradictory instances. A separate theorem counts the arithmetic gates in the factored evaluation circuit linearly in formula size; an independent finite enumeration checks 17,113 formula–assignment evaluations. **Evaluating a given assignment does not efficiently find one.** This is not a proof of `P=NP` or `P≠NP`, nor a new Millennium Prize solution.

## Millennium research attempt 003: exact restricted SAT semantics

[Research attempt 003](docs/research/MILLENNIUM_ATTACK_003.md) adds a narrowly scoped Lean theorem relating a **Boolean evaluation** of the disjoint `(x_i + y_i - x_i y_i)` product to a conjunction of disjoint OR clauses for every finite assignment, with an explicit satisfying witness. A standard-library regression exhaustively checks the finite cases up to six clauses. This is not a general polynomial-ring theorem, a uniform SAT-complexity result, mathematical novelty, or a solution to P versus NP. Clay's official 2026 listing has five unsolved problems, Navier–Stokes active under assessment after a September announcement, and Poincaré already solved externally; MathOS has no newly certified Millennium resolution.

## Independent mathematical review invitation (SAT1)

[Open reviewer call #30](https://github.com/tltmgnt/REMETHEON-AI/issues/30)
invites external mathematicians to examine the scoped SAT1 Lean choice-word
theorem, its literature context, and its weak connection to SAT complexity.
See the [external-review protocol](docs/research/papers/SAT1_INDEPENDENT_REVIEW_PROTOCOL.md)
and [author-side desk critique](docs/research/papers/SAT1_DESK_CRITIQUE.md).

The [independent-review register](docs/research/papers/SAT1_INDEPENDENT_REVIEW_REGISTER.v1.json)
begins with **zero expert reviews**; opening a public request does **not** mean
an independent evaluation has occurred. `lean_axiom_audit` checks transitive
Lean assumptions under the pinned toolchain. The external review intake
tool records submitted reports but **never** authenticates independence or
promotes any Millennium proof status automatically.

<!-- pea-assurance:start -->
## Psychometric Epistemic Assurance (experimental)

[PEA measurement tools](pea_assurance/README.md) · [Research specification](docs/researchos/PEA_RESEARCH.md)

Proposed Psychometrician × ResearchOS × TECT integration: offline calibration,
agreement and scoped advisory decisions. Includes synthetic tests and a proposed
blinded pilot; independent empirical validation and live controller integration
remain outstanding.
<!-- pea-assurance:end -->


## TECT-X: source-scoped thematic research assurance

The [six-theme analysis](docs/research/TECT_X_THEMATIC_ANALYSIS.md) and
[versioned evidence register](docs/research/TECT_X_THEMATIC_REGISTER.v1.json)
map computation-versus-proof limits, topological identifiability, adversarial
spectral results, novelty, and human review to explicit repository evidence.
Run `python -m mathos.research.tect_x_thematic_gate` to check source anchors
and fail-closed research-status consistency. **This checks documentation and
workflow scope only; it is not external validation or theorem certification.**

## TECT-X: topological proof-gap verifier (research prototype)

The [TGA intelligent proof-verifier prototype](docs/research/TECT_X_INTELLIGENT_PROOF_VERIFIER.md)
connects thematic evidence to MathOS's existing AND/OR proof-obligation engine,
detects scope mismatches, ranks unresolved proof steps and computes H0/H1 of the
**dependency graph**, not of a zeta zero space. Run
`python -m mathos.research.tect_x_intelligent_proof_verifier`.
It is a **rule-based structural audit**, not a semantic theorem prover or proof
of RH, BSD, or the open Selmer-infinitude assertion.

## TECT-X: Lean kernel proof certificates for finite graph topology

The [TECT-X formal verification layer](docs/research/TECT_X_FORMAL_VERIFICATION.md)
provides actual Lean 4.14.0 checking of four fixed finite chain deductions
and five additional input-driven finite graph cycle-space cases. The latter
produce ten universally quantified Lean propositions about exact mod-2
incidence kernels and linearly independent cycle bases, with zero-axiom
checks and auditable generated source artifacts.

Run `python -m mathos.research.tect_x_general_graph_certificates --check-lean`
with pinned Lean installed, or integrate with
`python -m mathos.research.tect_x_intelligent_proof_verifier --verify-general-graph-cycles`.
The checks **do not** prove arbitrary mathematical statements, RH, BSD or
Selmer infinitude; evidence-scope and open-obligation blockers remain.

## TECT-X: typed mathematical argument verification and faithfulness gaps

The [typed Lean proof-contract gate](docs/research/TECT_X_TYPED_ARGUMENT_VERIFICATION.md)
checks repository-reviewed mathematical deductions against separately authored
Lean reference proposition types using pinned Lean 4.14.0 and strict
zero-axiom auditing. It accepts new well-typed formalizations rather than
only the original graph examples. Run
`python -m mathos.research.tect_x_typed_argument_gate --check-lean` or
`python -m mathos.research.tect_x_intelligent_proof_verifier --verify-typed-arguments`.

**Limits:** A kernel-checked proof of a formal statement is not an automated
proof that the statement faithfully captures arbitrary human-language intent.
Independent semantic review and TGA mathematical bridge verification remain
separately tracked blockers. No open conjecture is certified.

## TECT-X: preliminary Selmer-infinitude manuscript (submission blocked)

The [preliminary LaTeX note](docs/research/papers/TECT_X_NONISOTRIVIAL_SELMER_PRELIMINARY.tex) audits exact rank-lower-bound certificates in a nonisotrivial elliptic family and an **elementary conditional** average-size implication. It does **not** prove infinitely many 2-Selmer-dimension-three fibers. The three underlying points and Pell-type family are already in Patel--Chakraborty--Chattopadhyay (2026, [published DOI](https://doi.org/10.21136/CMJ.2026.0080-26)); they are not claimed as new. See the [explicit missing proof obligations](docs/research/papers/TECT_X_SELMER_INFINITUDE_PROOF_OBLIGATIONS.md), [publication readiness audit](docs/research/papers/TECT_X_PUBLICATION_READINESS.md), and [machine-readable blocked gate](docs/research/papers/TECT_X_SUBMISSION_STATUS.v1.json). Neither software tests nor a successful LaTeX build constitute independent mathematical proof review.

- [Split binary rank certificates and formal refinement](docs/portfolio/RANK_FACTORIZATION.md): exact GF(2) factorization and Lean matrix-equation replay.
