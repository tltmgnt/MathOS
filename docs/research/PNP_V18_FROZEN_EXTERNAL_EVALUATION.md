# Phase 15 — frozen external evaluation

## Previous phase verification

PR #338 was already merged when inspected (7675f83643e75b08037120c62c0ca03d6af6c715). Run 46163203339 passed evidence 141034903550 and formal 141034903186; all fourteen named existing abstract Lean theorems axiom-free. Downloaded artifact 15270762141 (1131830 bytes) matched SHA256 470febbe635fb80c1dbf9d3e052fbe7e1bd6d5102410939ed923ec7f593368c3. ZIP CRC and all fourteen JSON hashes verified. Independently reran all seven standard-library-only archived audit programs on downloaded data, reproducing their JSON audit objects exactly. Phase 14 confirmed 386/386 archived decisions, 748 comparative positives, 196 RUP additions and 642 additional models. These are not unique proofs across phases.

## Freeze and external selection

Current base 837e2083970b9af0a873a399b9035aa474eda9fe. No research engine source changed. Freeze candidate, predecessor and contemporary full bucket-CDCL portfolio at this base. Manifest committed before any new external scoring at 88926a1a28b7db90762abe8ab4c34514ec1cf0da, blob ed8b5a119e4875b7000bb83f9c69e324a86284f3. Corpus mitchellh/go-sat at fc0e735aff48989326f256121b5ed6fc585858c3. Exclude 72 distinct blob IDs in six existing MathOS external manifests, choose four largest remaining blob IDs in each of six strata (uf20, uuf50, AIM SAT, AIM UNSAT, flat125, Dubois), 24 total, 12 SAT/12 UNSAT metadata labels. No selection by solver scores. The full checkout harness recomputes this selection from the Git tree, validates exact raw file blob hashes and byte lengths, records normalized collisions against the six historical manifests and within the new selection, retains every selected case. This is external and deterministic, not a third-party blinded or signed-orbit-disjoint experiment; other historical use outside the six manifests is not ruled out. Labels are corpus metadata until independently supported by replayed certificate or reference solver.

## Actual local preliminary external results

Before scoring, designated first two files in each of uf20, uuf50 and Dubois for a six-case preliminary run. GitHub connector fetched source contents at the pinned revision and checked each returned blob SHA against the manifest. Parsed signed literals were transferred in packed byte form, original clause count and FNV32 checksum verified locally; the reconstructed six-case JSON file SHA256 b6c403dcdb388659480c8cecc7b1fa67ab2ceddb600ff701885e792265337a1f (includes trailing newline). This is not a local verification of every original raw DIMACS blob; full raw byte verification is in new CI. Local raw.githubusercontent.com and git network DNS unavailable, python-sat unavailable, full current-main portfolio not locally executed. Exact local candidate, model constructor, previous portfolio, bucket proposer and indexed replay sources match frozen Git blobs after import-only adjustments (61d6b03c9ac3b621eacd91bae630abfa35468481, 98e8d3cc7b7167814bed4da334b14a334b94c2ab, 895e77e7df6b33cc18bdb429cd0d7f444b5bb857, 70820d17db6556f79c1a13d4829573fe1046a7e5, 9a0afad9849507d4b0f50449f18c2f8baf3f69b9). Same limited dependency slices as phase 14, not a full-package execution. Installed native libz3 version 4.13.3.0 used via C API with 1250 ms solver timeout; SAT assignments directly verified; UNSAT statuses corroborate metadata but no Z3 UNSAT proof exported/replayed.

Three repeat rounds, 72 isolated arm reports (6 cases x 4 arms x 3). Same 25000 cooperative work/1.25s for Python engines, 1 CPU affinity, 512 MiB address space, 3s CPU/parent-response ceilings for all. No process-resource outcomes. Every repeat reproduced exact Python result objects and work counters. Independent standard-library checker replayed all 18 positive Python model occurrences and 6 Z3 SAT model occurrences. No erroneous verdict detected.

| External case | Phase 14 frozen | Phase 13 | Bucket standalone | Z3 status |
|---|---|---|---|---|
| uf20-0880 | SAT | SAT | SAT | SAT |
| uf20-0658 | SAT | SAT | SAT | SAT |
| uuf50-0379 | UNKNOWN | UNKNOWN | UNKNOWN | UNSAT |
| uuf50-0522 | UNKNOWN | UNKNOWN | UNKNOWN | UNSAT |
| dubois20 | UNKNOWN | UNKNOWN | UNKNOWN | UNSAT |
| dubois28 | UNKNOWN | UNKNOWN | UNKNOWN | UNSAT |
| Certified by Python | 2/6 | 2/6 | 2/6 | not comparable: 2 models replayed, 4 UNSAT statuses |
| Reported work per repeat | 113638 | 113638 | 103931 | no comparable counter |

This is a negative generalization result, not an efficiency gain. Frozen phase 14 has no new decisions versus previous or standalone on this external subset, and uses 9.34% more reported work than standalone. The candidate never reached near-Hall retrieval on these six. Median of aggregate parent times across three local repeats (seconds): previous .061890, candidate .063709, bucket .065719, Z3 .151612. Very small, includes startup and transfer, no speed superiority inference.

## Post-result diagnostics, not primary scores

At unchanged 25k total the two Dubois affine subroutes exhausted with quotas 4626 and 4602. Running existing affine standalone with 25000 units/5s cooperative cap independently proved both UNSAT in 4839 and 6775 reported units, with 40 and 56 cited equations respectively; dual certificates replayed from original clauses. This is an observed allocation obstruction in these two cases, not proof that a different routing policy will preserve coverage on the full corpus. Separately at 100000 units/5s, standalone bucket proved uuf50-0379 and uuf50-0522 at 28862 and 35940 units and dubois20 at 81786; dubois28 still exhausted. All 254 RUP additions in these three diagnostic UNSAT results independently checked. Higher-budget decisions are not credited at 25000. No policy retuning in this PR.

## Full external gate staged

Five arms: frozen phase14, phase13, bucket standalone, full current-base bucket portfolio and Glucose4 (python-sat==1.8.dev24). Three repeats x 24 cases x 5 arms = 360 planned runs, rotated order. Common one-core, 512MiB RLIMIT_AS, three-second RLIMIT_CPU and hard subprocess timeout. Python cooperative 25000/1.25s; compiled solver has no equivalent cooperative units and runs within common hard ceilings. Online Python checks are inside measured solver time; separate external replay is measured independently and not part of the common solver ceiling (15s/20M bound for Glucose DRUP; full main uses existing audit caps). Report both claims and credited decisions, count timeout/exhaustion as UNKNOWN, invalid proof/disagreement hard failure. Record individual payloads and aggregate all-repeat coverage, any-repeat coverage, instability, per-case median timing, work and status; no gate requiring a favorable candidate score. Candidate/previous/bucket certificates independently checked by existing stdlib audit routines; full main portfolio uses its repository verifier, not a separate complete implementation; Glucose models checked directly and UNSAT via repository DRUP checker independent of compiled proposer. Full package CI not yet completed. No production changes, merge, or gate weakening.

## Obligations

Do not optimize against the newly frozen 24-case manifest before completing and recording the comparison. Only after that evaluate a separately frozen routing hypothesis on a new disjoint sample, e.g. reserve a sufficient affine quota when complete parity patterns are detected. Larger external corpora, independent third-party selection, robust timing, full implementation formalization and unrestricted complexity remain unresolved. No claim of P versus NP resolution.

## Historical replay after the namespace migration

The frozen evaluation workflow uses a detached worktree at engine revision `837e2083970b9af0a873a399b9035aa474eda9fe`, with the original external probe and pre-scoring manifest taken from historical revision `9ea17bc93a08988ff6349cb149a957007df62637`. The manifest blob must match the preregistered identifier both in the submitted tree and historical harness. Engine source is checked before and after replay; the original independent audit dependencies are supplied by the frozen worktree. Both source revisions are recorded with the output digests. This replay is historical evidence only, not validation of migrated engine implementations or release authorization. The current namespace must pass its separate regression workflows.

## Migration verification handoff — 2026-12-03

The source-checkout paired execution gate passed at revision `73d978d8f34af435fa5f86b99f386279fd5fd7a8` ([run 47143819848](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47143819848)); the temporary offline installed-namespace rehearsal passed at revision `87a289969d868048d75ea0fdb0dd7eeaf63e1649` ([run 47145129214](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47145129214)). See the [installed namespace rehearsal assessment](REMETHEON_INSTALLED_NAMESPACE_REHEARSAL.md) for artifact verification and scope. Neither check substitutes for external evidence.

Preflight for the unchanged historical replay: both pinned engine and harness commits resolve in the repository. The engine tree is `0ced27230f478868d74319e2cb15ccc61be64292`, harness tree `3ddfbb6c633fca0eeffaba5bd152e1166b1353ea`. The manifest and independent probe paths are absent at the engine revision (contents endpoint returns 404). The harness and submitted tree have the exact same manifest blob `ed8b5a119e4875b7000bb83f9c69e324a86284f3` with 24 cases, 72 excluded blobs and corpus revision `fc0e735aff48989326f256121b5ed6fc585858c3`. The original harness probe blob is `de7e5bfeb311079415bc181cbef5ceb65ebf3014`; the migrated tree's probe is a different blob, and must not replace the historical probe for this replay. The workflow remains byte-identical to blob `15874c479d7b47993e5e649459beea0472422552`.

This append-only verification note is in an existing PR path filter of the frozen external workflow, so the documentation update is intended to request its ordinary PR-triggered replay without changing the protocol, corpus, historical source, quotas, acceptance rules, or workflow file. No full external replay result was located for the reviewed migration head. Do not claim any of the 360 planned arm runs until actual execution and artifact verification complete. A successful historical run would validate the pinned historical evaluation, not migrated external performance; that would require a separately approved paired protocol. No tuning or solver promotion is authorized.

Production release remains HOLD.
