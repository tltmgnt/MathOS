# REMETHEON AI — Independent evidence assessment

## Reviewed subjects and scope

Reviewed PR head: `6cb1d339543e0f5add013776b4af6ee5a21f7a62`. The synthetic and near-Hall jobs actually checked out merge commit `8d8bae5b2fc251ed576b386e3693901289f540dd`. Its parents are base `9c608da8d736941d86b4d5e2c82f8cae84ab87da` and the reviewed head; both the merge commit and reviewed head have Git tree `a3f9122e19c1a792acad316029d69d536fe8e416`. Thus the inspected job tree matches the reviewed branch tree, despite different commit identifiers. The consumer inventory identifies the branch head itself.

Comparison subject: `c6e5ef75f8ead4887dd5606f7621d7a47167cab6`. The only branch-tree difference between the comparison and reviewed subjects is the 121-line residual reference review document. The comparison is a repeatability check across that documentation delta, **not** a pre-migration versus post-migration equivalence experiment.

No frozen inputs, independent tests, mathematical implementations, workflows, aliases, or acceptance thresholds are changed in this assessment. The reviewer checked downloaded artifacts and source protocols; no independent local mathematical solver execution is claimed. CI replay results are attributed to existing jobs, not an external reviewer.

## Downloaded artifacts

All seven archives below had their ZIP SHA-256 recomputed and matched the GitHub artifact digest. For the six mathematical evidence archives, every file listed in SHA256SUMS was rehashed; the manifest covered exactly the non-manifest members in each archive (58 member hashes total). The inventory has no inner SHA256SUMS.

| Subject | Artifact / workflow | ZIP SHA-256 | Inner files checked |
| --- | --- | --- | ---: |
| Reviewed | [15743458706 — synthetic](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47141639679/artifacts/15743458706) | `13a997107affa544b90d6a01638e8daba2b761e58e5e826d628ddd120d3c0991` | 8 |
| Reviewed | [15743692640 — near-Hall](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47141639216/artifacts/15743692640) | `522cd638155436e7b51d632b497350de5e9c4e254b1214ac87dbfaac0a478549` | 14 |
| Reviewed | [15744632441 — inventory](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47141639093/artifacts/15744632441) | `14b6be10232e862ebd8e4729e1798090bdf679683cb0f8c7446a7f5baad782f1` | n/a |
| Comparison | [15744063182 — synthetic](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47140784083/artifacts/15744063182) | `c0581da38b915be684bcde8168c4b48432f621d802ef64ca43335cbbbb68b763` | 8 |
| Comparison | [15744686731 — near-Hall](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47140782972/artifacts/15744686731) | `11280959a5c1df1b367d903928f98529111da871d465875aaf3cc147b07271f4` | 14 |
| Comparison | [15743673080 — matching](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47140784086/artifacts/15743673080) | `45c727bd3a865ab8cd56ffee5fea9555048e72533fcf268cf409d33f8ebe7c3d` | 7 |
| Comparison | [15744457493 — budgeted](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47140783390/artifacts/15744457493) | `ac7f9c2414a8c9f43a2b1b30122dc000dc7ed3f7883837761bd6b4dc5d7ca4db` | 7 |

## Structured provenance and repeatability

For both synthetic archives and the comparison matching/budgeted archives, recomputed canonical JSON digests (sorted keys, compact separators, ASCII encoding). Verified scheduler-to-source, failure-to-source/scheduler, library-to-source/scheduler/failure links, final report upstream list, case-list manifest digest and embedded library digest. Both synthetic development reports' upstream lists also matched. These are digest-link and manifest consistency checks, not a proof of origin outside the recorded CI context.

Compared the complete JSON data structures across the two subjects (not just aggregate outcomes). Synthetic: audit JSON byte-identical; seven other JSON files differed only in observed elapsed/cpu/wall/verification time, max RSS, or upstream digest-link fields. All changed upstream links were recomputed against their respective artifacts. No other differences were found. Near-Hall: 11 of 14 JSON files byte-identical, including all seven audit JSONs; the three differing JSON files (general, multifamily, near) differed only in per-arm wall_seconds fields (2,980 values). No timing-equivalence claim is made.

The consumer inventory for the reviewed head contains 186 raw findings and 71 dynamic classifications; both arrays exactly match artifact 15743426855 from the comparison subject. Coverage is 1,380/1,380 Python files, 353/353 legacy-only research Python files, 2,491 text-scanned files, zero scan errors, 33 CLI and 37 module bridges. Alias retirement remains unauthorized.

## Evidence results and limitations

### Synthetic independent frontier — reviewed subject

[Evidence job](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47141639679/job/144378444298) completed; audit status: positive_claims_replayed. The protocol reconstructs its case manifest using an independent finite truth-table reference, rejects normalized input overlap with development and library evidence, pins policy/library/template digests and checks all arm reports and aggregates. The source explicitly labels this frozen synthetic, not blinded or orbit-disjoint. Positive replay uses the repository replay implementation; it is not independent proof of all code refinement or all search failures.

| Arm | SAT | UNSAT | Unknown | Decided / 30 |
| --- | ---: | ---: | ---: | ---: |
| v12 | 5 | 4 | 21 | 9 |
| v14 | 5 | 5 | 20 | 10 |
| v15+v12 | 5 | 4 | 21 | 9 |
| v16 | 18 | 5 | 7 | 23 |
| v17+v12 | 5 | 4 | 21 | 9 |
| v18 | 18 | 5 | 7 | 23 |
| v18-no-retrieval | 18 | 5 | 7 | 23 |

210 arm reports across 30 cases. V18 does not demonstrate additional coverage over V16 or its no-retrieval ablation on this set. Seven V18 unknowns remain. The 22-case public development set is separate; all three of those arms decide all 22. Neither result is an external blind test or general complexity result.

### Near-Hall — reviewed subject

[Evidence job](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47141639216/job/144378443415) and formal job 144378442655 completed successfully. Near-audit records 386 cases, 772 arm reports, baseline 124 SAT / 238 UNSAT / 24 unknown, candidate 148 SAT / 238 UNSAT / zero unknown. Independent audit reports 386 candidate and 362 baseline positive certificates, 24 paired gains and three rejected tampering tests. Reported work is 2,658,089 candidate vs 2,903,911 baseline; these counters are not a CPU-time claim. Archived and related synthetic cases, not a new external holdout. Audit scope is certificate/reference replay, not timing authentication.

### Matching and budgeted — comparison subject only

Matching and budgeted archives each contain 24 archived development cases, with 24 decided by the respective matching-first candidate and 14 by V18 (10 unknown). Both audits report positive_claims_replayed. Their common manifest and library pins match recomputed digests. This is an already-probed matching-oriented regression set, not independent evidence of universal dominance. The reviewed-head matching run 47141643614 was in progress and budgeted run 47141643550 was queued at assessment; no reviewed-head result is claimed for these two.

### Frozen external evaluation — unresolved

Source inspection of the external probe confirms a pinned historical corpus revision, 72 excluded blobs, 24 selected cases across six strata, three repeats per arm, bounded workers, report provenance and replay checks. The probe is a frozen external development evaluation, not a fresh blind evaluation. No run of the frozen external workflow was located among the reviewed head's retrieved PR runs (including page two); no reviewed-head external artifact or outcome is asserted. Do not infer success from synthetic results.

## Acceptance disposition

- Nine canonical trigger entries remain missing across three independent workflow path lists, as recorded in the residual reference review. Retain existing triggers and evaluation protocol until independent review explicitly approves any change. The frozen external workflow is a separate restricted-trigger policy.
- Canonical-vs-compatibility execution with the same frozen input artifacts, including installed-package behavior and full proof/model equivalence, has not been run as a paired experiment here.
- A complete release requires exact-tree external evidence, review of all required workflow conclusions, independently approved trigger coverage, package-level import/CLI/serialization compatibility, an explicit external consumer support policy, and independent acceptance. Scope all claims to the evaluated cases and replay contracts.
- No general SAT completeness, polynomial-time result, P=NP result, solver promotion, alias retirement, merge or deployment is authorized.

Production release: HOLD.


## Supplemental evidence — same reviewed subject

The matching and budgeted workflows subsequently completed successfully (budgeted formal job also passed). Both evidence logs confirm checkout of the same merge commit and the archived SHA-256 values.

| Reviewed-subject archive | ZIP SHA-256 | Inner files checked |
| --- | --- | ---: |
| [15745192649 — matching](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47141643614/artifacts/15745192649) | `8750cd630965af6a9f214c0ef82ac4e87d30e8db401509a0a07ea1fe997c549d` | 7 |
| [15743113095 — budgeted](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47141643550/artifacts/15743113095) | `a2379c8868b8645c1c47ad8c6ade112c3cc67d72d9b68af011d399977ff8e904` | 7 |

Recomputed both ZIP digests and all 14 manifest-member hashes; recomputed all upstream links, final case manifests and library hashes using canonical JSON. Both audits report positive_claims_replayed. In both complete JSON comparisons against the corresponding comparison-subject archives, audit and self-test files were byte-identical and all remaining differences were confined to observed timing, RSS or recomputed upstream digest-link fields. Each matching-first arm decided 24/24 (12 SAT, 12 UNSAT); each V18 comparator decided 14/24 (7 SAT, 7 UNSAT, 10 unknown). Budgeted reported work remains 223,458 candidate versus 1,124,302 comparator; the protocol explicitly states counter units are not CPU-equivalent.

Cumulative verification for this assessment: nine ZIPs, eight mathematical evidence archives, 72 inner-file hashes, four paired repeatability comparisons. The frozen external evaluation and actual canonical-versus-compatibility paired experiment are still outstanding. Production release remains HOLD.
