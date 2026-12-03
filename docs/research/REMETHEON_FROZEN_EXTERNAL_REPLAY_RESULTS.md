# Frozen external evaluation — verified historical replay

## Scope and provenance

Reviewed migration subject: `b5270d44210b07b48741dd288657be228ac803a2` (tree `7f8ff8a501a67e3f02ee39f769c4e3c89dc9afc5`). [PR #704](https://github.com/tltmgnt/REMETHEON-AI/pull/704). [Workflow 47146610425](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47146610425), [evidence job 144396237932](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47146610425/job/144396237932) completed successfully. The job checked out the submitted head and corpus, then executed the historical engine/harness in a detached worktree, not the migrated engines. The frozen external workflow is unchanged.

| Pinned item | Identifier |
| --- | --- |
| Frozen engine | `837e2083970b9af0a873a399b9035aa474eda9fe` |
| Historical harness | `9ea17bc93a08988ff6349cb149a957007df62637` |
| Corpus revision (mitchellh/go-sat) | `fc0e735aff48989326f256121b5ed6fc585858c3` |
| Preregistered manifest blob | `ed8b5a119e4875b7000bb83f9c69e324a86284f3` |
| Workflow blob | `15874c479d7b47993e5e649459beea0472422552` |

[Artifact 15746154354](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47146610425/artifacts/15746154354), 203,204 bytes. Downloaded ZIP SHA-256 recomputed as `85603ca3f5cec2e4c0c3d40ba048166216650ab3d4141a53644b7635f867c11b`, matching published metadata and job log. ZIP CRC passed. Recomputed all seven SHA256SUMS member hashes (five JSONs and two revision markers); the manifest covers all seven non-manifest members. Both revision markers match the pinned identifiers above. The embedded manifest was serialized in the original key order and indentation with its trailing newline (5,571 bytes); its Git blob hash exactly reproduced the preregistered blob. Recomputed library hash `38183b12d698ccb6d4467b33a45dfc4620de6931d446b2ca69ace216848ffdf4`; all three final upstream digest links plus scheduler-to-source and failure-to-source/scheduler links matched. All 24 report cases match the embedded manifest, each with five arms and three repetitions. The historical audit reported zero normalized collisions in its specified comparison with the 72 excluded blobs and within the selected sample; this is not a global or signed-orbit-disjoint guarantee.

## External coverage (no favorable-score gate)

The frozen evaluation used 24 public external cases in six strata, three repeats per arm, one core, 512 MiB address-space limit, three-second hard CPU/parent-response ceilings, Python cooperative quota 25,000 and 1.25 seconds. The compiled reference has no comparable cooperative work counter. The 360 report records were inspected; every credited and claimed verdict agrees with the case label or is unknown. Recomputed the complete per-arm/per-stratum summary (including recorded timing aggregates), positive counts and all/any-repeat coverage; both archived report and audit summary matched exactly. No unstable verdict across repeats, wall timeout, process-resource or replay-exhausted status recorded. Timing and negative-search authenticity are not independently certified.

| Historical arm | SAT cases | UNSAT cases | Unknown cases | All repeats decided | Positive occurrences / 72 | Reported work across repeats |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Candidate (phase 14 / Near-Hall) | 7 | 3 | 14 | 10/24 | 30 | 1,377,513 |
| Predecessor (phase 13) | 7 | 3 | 14 | 10/24 | 30 | 1,377,513 |
| Standalone bucket CDCL | 8 | 3 | 13 | 11/24 | 33 | 1,183,440 |
| Full contemporary portfolio | 5 | 3 | 16 | 8/24 | 24 | 1,316,541 |
| Glucose4 | 12 | 12 | 0 | 24/24 | 72 | not comparable |

Total: 189 positive report occurrences (117 SAT, 72 UNSAT), 171 unknown occurrences. These are repeated observations, not 189 distinct proofs. Candidate and predecessor match on all 72 payload objects and verdicts exactly (excluding the separate observed time fields). All/any-repeat decided case counts agree in every arm. The candidate, predecessor, standalone and compiled reference each have identical payloads across all three repeats for each case; the full portfolio has identical payloads on 8/24 cases, although its credited verdicts are stable on all 24. No claim of full payload repeatability for that arm.

| Stratum (4 cases each) | Candidate | Predecessor | Bucket | Full portfolio | Glucose4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| uf20 | 4 | 4 | 4 | 4 | 4 |
| uuf50 | 0 | 0 | 0 | 0 | 4 |
| AIM SAT | 3 | 3 | 4 | 1 | 4 |
| AIM UNSAT | 3 | 3 | 3 | 2 | 4 |
| flat125 | 0 | 0 | 0 | 0 | 4 |
| Dubois | 0 | 0 | 0 | 1 | 4 |

Negative generalization result: the candidate adds no decisions versus its predecessor, loses one AIM SAT case versus standalone bucket, and records 16.40% more work than standalone on this fixed sample. Full portfolio uniquely decides one Dubois case among the historical Python arms. Glucose4 decides every case in every repeat. Work counters across architectures are not equivalent to CPU time; no speed superiority is inferred. Passing this evidence workflow is an integrity/replay result, not a favorable candidate result or solver promotion.

## Separate witness verification

Beyond reading the successful historical CI replay, the reviewer fetched each of the 24 source DIMACS files directly from the pinned corpus revision through the repository connector. Independently recomputed the Git blob SHA-1 over the raw ASCII bytes including the Git blob header; matched all 24 pinned hashes and byte lengths. Parsed the declared CNF dimensions and every clause, checking literal bounds and clause count against the archived case record. Direct raw-URL download was unavailable; the connector supplied the original ASCII content. No changes to the corpus or historical harness.

For each credited SAT payload, recursively extracted its unique full Boolean assignment, rejecting ambiguous/missing assignments. Deduplicated equal assignments per case across arms/repeats. A separate literal-evaluation checker validated every original clause against each of the 12 distinct case/model pairs, covering all 117 SAT report occurrences.

For UNSAT payloads, extracted the clause-addition sequences from the bucket certificates and the compiled reference DRUP traces; deduplicated equal sequences per case. A separate unit-propagation checker verified reverse unit propagation for every addition, using the negation of that proposed clause and the original clauses plus previously verified additions; required a terminal empty clause. Deletion lines from the DRUP traces were deliberately omitted and learned clauses retained, which preserves the soundness of an addition-only RUP refutation. This verifies the refutation additions, not deletion bookkeeping. All 15 distinct case/proof pairs passed, covering 69 UNSAT report occurrences. Verified 1,040 additions across the distinct sequences (3,489 counting occurrences). The remaining three UNSAT occurrences are the identical full-portfolio affine certificate on dubois20. Checked all 40 cited ternary scope equations against the four source clauses in each block by exhaustive eight-row local truth tables, then XOR-summed the scopes and RHS: empty variable support and RHS 1, i.e. contradiction 0=1. Source clause ordering within a four-clause block is immaterial.

| Independent witness check | Distinct case/witness pairs | Covered report occurrences |
| --- | ---: | ---: |
| SAT full assignment | 12 | 117 |
| Addition-only RUP refutation | 15 | 69 |
| Affine parity contradiction | 1 | 3 |
| Total | 28 | 189 |

These are one-off independent witness checks performed on the downloaded report and pinned original inputs, not a separately committed automated replay tool or a rerun of solver searches. The checks do not authenticate timing, exact resource exhaustion, route traces, every internal portfolio metadata field, or all possible input behavior. No UNSAT conclusion is drawn from unknown reports.

## Migration gate disposition

All 108 workflow runs returned for the reviewed subject (first 100 and eight on the second page) completed successfully at inspection, including the frozen historical evaluation, source-checkout namespace equivalence, installed namespace rehearsal and namespace dependency audit. Downloaded [inventory artifact 15746014720](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47146607522/artifacts/15746014720) matched SHA-256 `c8d9bc94d786308dad825c659cc4bcc7ed07b8024b172f1a1449e99a805d5a34`. Exact subject matches; the 188 raw findings and 73 dynamic classification records are byte-equivalent as parsed JSON arrays to those in artifact 15746915434. Coverage 1,384/1,384 tracked Python files and 353/353 legacy-only research files; 2,499 text files scanned. Alias retirement remains unauthorized.

Next release evidence should be a separately reviewed migration-specific external execution comparison: freeze the current canonical and compatibility entrypoints, pin the same input manifest and upstream evidence, define same-input verdict/certificate equality and mismatch disposition before execution, and preserve the historical baseline exactly. This would be compatibility regression on a now-scored public sample, not a new blind generalization test. Any new routing hypothesis needs a new, independently selected disjoint holdout, not tuning on these results. Nine independent trigger entries, production distribution metadata and dependency locks, external callers, and independent release acceptance remain unresolved.

This assessment records the completed historical replay without changing existing mathematical source, formal proofs, frozen data, tests, workflows, quotas or acceptance gates. No new solver promoted, no alias retired, no merge or deployment. Production release: HOLD.
