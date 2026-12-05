# Open-ended certified research v2

Follow-up to #358. The new opt-in APIs remove hard-coded variable, clause,
literal, transformation-depth, candidate-width/count and bundle-byte ceilings
from this Boolean/GF(2) path. Version-one APIs, registries, tests and immutable
memory identities remain unchanged. Existing consumers must opt in.

- Iterative DPLL with unit propagation returns a SAT assignment or RUP proof.
  Every result from an injected solver is checked. No mandatory enumeration of
  the assignment universe; exponential worst-case search/proof sizes remain.
- Gaussian elimination on integer bitsets returns an assignment or original-row
  contradiction support, checked by substitution/XOR.
- Parity is encoded using a linear number of fresh XOR gates, with existential
  projection to the original universe.
- Affine recognition grows the affine hull of SAT witnesses (each new witness
  increases dimension), then uses SAT refutations to prove inclusion in one
  direction and linear certificates for every CNF clause in the other.
  Nonaffine evidence consists of original models and a falsifying point in
  their affine hull. Empty seeds have an UNSAT certificate.
- Arbitrary finite CNF equivalence chains are checked by mutual entailment;
  edge iterables may be streamed. Portable bundles bind endpoint parity
  evidence to the original seed via the chain. They are not authenticated.
- The SQLite agenda commits one verified objective and cursor transactionally.
  It explores all nonempty parity supports of a fixed finite seed (not just
  width three), resumes after restart and stops on inconsistent seeds.
  Stored results are replayable, not admitted to v1 knowledge automatically.
- Lean source states arbitrary-length equivalence/entailment preservation and
  recursive XOR gate semantics. It is checked by CI independently of v1
  manifests. It is not a formal refinement of the Python implementation.

Example:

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
        print(agenda.step())
    finally:
        agenda.close()

Run:

    python -m unittest discover -s tests -p 'test_open_research.py' -v
    lean formal/OpenResearch.lean

## Scope and remaining work

No arbitrary numeric ceilings in these v2 algorithms does not mean infinite
resources or a guaranteed terminating solver for arbitrary mathematics.
Python/SQLite/OS resource limits remain. Reference DPLL and the proof checker
are not optimized CDCL/LRAT engines. The solver is replaceable via a callable
returning checked RUP/SAT evidence; no external solver adapter is supplied.
CNF-to-CNF chains require the same variable universe; auxiliary parity gates
are handled by a dedicated deterministic encoding, not general heterogeneous
transformation graphs. The portable bundle still materializes its contents;
streamed edge replay and per-objective SQLite persistence are not a distributed
proof store. The agenda checkpoints between objectives, not inside SAT search.
The v1 bounded path remains available. No new mathematical domains, Mathlib
integration, universal proof search, measured speedup, mathematical novelty,
or Millennium Prize result are claimed. Further work includes typed general
proof obligations, external solver integration, general proof graph storage,
formal implementation refinement, domain-specific engines and independent
research evaluation.
