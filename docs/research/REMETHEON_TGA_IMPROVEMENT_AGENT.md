# TGA improvement agent — bounded evidence campaign

This is a dedicated TGA campaign patterned on the existing ATGA-R advisory/acceptance separation and MRA-X fixed-family planner. It adds no package bytes or changes to legacy mathematical reports. The preceding dual certificate workflow [47179675502](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47179675502) passed at 8d026def2f6be87ed63b884f8f1cb700e486c9dd. Downloaded artifact 15760688421: 57,429 bytes, SHA-256 5f06d847c361e46c69a1ab49a7fc80915991917a4c7c489e4ac8ea2e485741ef, CRC and both manifest member hashes checked. 269 modeled cases, 5,012 oracle assignments, maximum 64 open leaves; this is finite authored-model evidence.

## Process

Observe a clean committed subject; plan from prerequisite-constrained fixed tasks; run one eligible task; independently check the results; record each result digest and choose the next frontier. Stop at first failure or task budget, keep completed evidence and the next review action. No arbitrary shell, generated patch execution, autonomous commit, release or claim promotion. Offline by default. No persistent background process. A new run on a revised committed subject requires fresh checks; a packet is not an approval or a transferable execution receipt.

| Task | Acceptance |
| --- | --- |
| baseline | Reproduce all 269 dual-verifier cases and 5,012 oracle assignments |
| adversarial | For each baseline case omit a completion/blocker where present and alter the graph hash; require the specific rejection |
| scale | Six sparse 128/256/512-leaf AND/OR certificates, 256 completions in eight-pair product, deliberate verifier exhaustion |
| cost | Exact positive-integer minimum-cost interventions and all tied optima compared with independent assignment closure for 256 seeded models |

All tests operate on authored finite graphs. Cost is a synthetic intervention weight, not mathematical difficulty. Sparse controls do not prove general polynomial scaling. Verifier limits are operation/object bounds, not security isolation; CI has a wall timeout. Completion of automated profile is not perfect-rating acceptance. Formal Lean refinement, independently curated held-out benchmark evaluation, human usefulness assessment, and production acceptance remain explicit manual tasks. No automatic gate waiver.

## Reproduce

    python -m tools.tga_improvement_agent --output artifacts/tga-agent
    python -m tools.tga_improvement_agent --replay artifacts/tga-agent/campaign.json

A bounded partial campaign can use --max-tasks 1. A supplied --advice file must be a JSON list containing the four task IDs exactly once; invalid advice falls back to deterministic ordering. Optional live advice requires both --model MODEL and --allow-live-model, a separately configured OpenAI SDK/key and approved spending. Only public fixed task descriptions and dependencies are sent; no source, evidence or logs. The model can suggest ordering only, and prerequisites always override it. Live failure stops rather than silently claiming provider success. CI never invokes a live model. Replay uses only retained normalized order and reruns deterministic tasks; it does not authenticate provider provenance. The model-call path is implemented but not exercised in CI.

Five unit tests cover prerequisite ordering, task budgets, failure stops, tamper/replay rejection, JSON round-trip replay and real scalability controls. New CI pending. Production release HOLD.

## First full campaign and formal acceptance follow-up

Run [47180526313](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47180526313), job 144518199500, succeeded on 3a3175547166ddb18c39154c00990d12a187c8f5, tree d560e4baf7633050f0b66f7cf592d783b3cfc601. Five unit tests, all four tasks and fresh packet replay passed. Original artifact 15762728253 (94,134 bytes), outer SHA-256 8f981abf53a4cd2b697d6842dd27dfc2686f41793518270e4e82fd3d430fadd9, CRC and canonical campaign fingerprint 762807185f196d5ec8ec94b52ab6745e0429d1b01601f359406b27742c4c6b97 verified; all four task hashes independently recomputed. Baseline 269 cases/5,012 oracle assignments; 722 rejected mutations; seven scale controls (128/256/512-leaf sparse AND/OR, eight-pair product with 256 completions and eight blockers); deliberate exhaustion; 256 cost cases/4,978 exhaustive assignments. Largest measured verifier work 2,365,959 for 512-leaf AND. No live model execution. Repeated packet execution is not independent scientific acceptance.

Add formal/TGADualAcceptance.lean: eleven scoped declarations proving abstract least closed-set semantics, monotone target truth, local deletion/restoration implies inclusion minimality, no uncovered assignment iff coverage, and exactness of both completion/blocker families up to mutual inclusion. The abstract predicate domain is the selectable universe; for grounded graph applications nonselectable vertices must be excluded from input assignments by a later refinement. The no-uncovered hypothesis is the proposition represented by the coverage CNF; equivalence of the actual Python encoder/search to that hypothesis is NOT established. The grounded semantics is an intersection of closed supersets, not a verified implementation of queue counters. No new proof about the underlying mathematical subject.

Separate CI uses the existing Lean 4.14.0 toolchain, warnings as errors, exact eleven transitive axiom reports restricted to standard Lean axioms, source digest and subject/tree binding. Two parser tests check missing/duplicate reports and nonstandard axioms. No local Lean executable was available; compilation and axiom acceptance are pending CI. Installer uses the repository's existing mutable bootstrap script convention, not a pinned installer supply-chain guarantee. Next: inspect actual kernel evidence, then bridge finite selectable leaf encoding, grounded closure execution and CNF search correctness. Formal semantic theorem alone cannot close the implementation-refinement gate or earn a perfect rating. Release HOLD.
