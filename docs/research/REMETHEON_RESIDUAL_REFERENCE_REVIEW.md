# REMETHEON AI — Residual reference review

## Subject and verified evidence

Reviewed subject: `c6e5ef75f8ead4887dd5606f7621d7a47167cab6` (draft [PR #704](https://github.com/tltmgnt/REMETHEON-AI/pull/704)).

[Consumer inventory artifact 15743426855](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47140783083/artifacts/15743426855). Downloaded ZIP SHA-256 independently checked against the published digest:
`5f8d286502bb72a47bb19ddcaae6b9d5749366661d099726cf6887aff69f0d91`.

[Exact-subject regression job](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47140783083/job/144375361078): 24 tests passed. Inventory: 1,380 of 1,380 tracked Python files, 353 of 353 legacy-only research Python files, zero scan errors, 2,490 text-scanned files. Compared with artifact 15743591238: exactly 13 raw dynamic findings removed, no new raw findings. All 71 remaining dynamic signals have finite source candidates; that is not a runtime dependency proof.

| Raw kind | Previous | Reviewed |
| --- | ---: | ---: |
| Relative import | 0 | 0 |
| Absolute import | 13 | 13 |
| Literal reference | 102 | 102 |
| Dynamic import signal | 84 | 71 |
| Total | 199 | 186 |

## Residual non-dynamic classification

All 115 non-dynamic raw findings (103 distinct file/line sites in 49 files) reviewed. Twelve source lines have both an AST absolute-import finding and a literal-reference finding; do not count these as two separate edits.

| Class | Disposition | Absolute | Literal | Total |
| --- | --- | ---: | ---: | ---: |
| T | Retain compatibility and dataset path triggers | 0 | 47 | 47 |
| C | Retain explicit legacy CLI help smoke checks | 0 | 29 | 29 |
| I | Independent evaluation dependencies: preserve for independent review | 10 | 18 | 28 |
| F | Scanner-marked frozen workflow/probe: preserve unchanged | 3 | 6 | 9 |
| H | Historical pinned provenance: preserve unchanged | 0 | 2 | 2 |
| Total | | 13 | 102 | 115 |

The 47 T findings are legacy path filters in 31 workflow files. Seven SATLIB-prefix filters also match the retained manifest; the corresponding canonical Python prefix is already present. The other filters retain compatibility-source change coverage alongside canonical path filters. The 29 C findings are legacy CLI help smoke commands in 29 workflows, not operational evidence-generation commands; they are retained as compatibility checks.

The 13 absolute imports are all in four independent evaluation source files. The 24 independent/frozen literal findings consist of 12 duplicate import-text findings and 12 evidence-generation CLI commands in four independent/frozen workflows. The external probe is classified I rather than F because the inventory's frozen flag is false for that path; its source describes frozen external evaluation and it remains protected by the independent-review policy. The two H findings are pinned historical source citations in the baseline audit. No ordinary non-independent operational migration candidate was identified in the 115-row set.

## Review gate: independent workflow trigger gap

The budgeted, matching and independent synthetic frontier workflows use the benchmark, scheduler and failure-synthesis modules through compatibility CLIs. Their PR path lists do not include those three canonical module paths (nine missing path-list entries across three workflows). The frozen external workflow has its own restricted PR path list and explicit historical corpus checkout; it is a separate provenance-sensitive gate. These observations do not establish a runtime failure. Do not edit any of the four workflows or their independent probes in this batch. Request independent review of trigger policy and perform exact-subject runs, artifact digest verification, and full evidence/replay comparison before deciding whether to change evaluation entrypoints or trigger lists.

## Exact-source ledger

Each row gives the file, its Git blob at the reviewed subject, classification and source line(s). A = absolute-import; L = literal-reference. Each listed line/kind uniquely identifies one inventory finding at this subject; the original artifact retains the alias field. Source links point to the reviewed subject, not a moving branch.

| File | Source blob | Class | Line/kind |
| --- | --- | --- | --- |
| [.github/workflows/pnp-adaptive-decision-v16.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-adaptive-decision-v16.yml) | `6616baf6b1697c2d584d2fea6a5f272e2b4e2aea` | C | 32L |
| [.github/workflows/pnp-analogy.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-analogy.yml) | `2ed622d72dfa22e2cbb60827583df681205e31fb` | C | 46L |
| [.github/workflows/pnp-bucket-cdcl.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-bucket-cdcl.yml) | `95cb913c237939a0a7157e9b636b2702ccdc31ab` | T | 13L |
| [.github/workflows/pnp-certified-learning.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-certified-learning.yml) | `c3d8fb3630f84c6b46d7d280344daafa15925327` | C | 40L |
| [.github/workflows/pnp-color-domain.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-color-domain.yml) | `c50e697405f35c9f806a49503d4a7d71f8c486bb` | T | 13L |
| [.github/workflows/pnp-coloring-repair.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-coloring-repair.yml) | `232448ec8d33f1b277dbea4497ef0fc2263dd93f` | T | 13L |
| [.github/workflows/pnp-constraint-algebra.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-constraint-algebra.yml) | `1ebc7ee923aa12369e4af4468b4f91eee5c247e5` | C | 43L |
| [.github/workflows/pnp-domain-first.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-domain-first.yml) | `0b3c3f625b5ff9ee6051a64fb09220d3a7f0b42e` | T | 13L |
| [.github/workflows/pnp-external-satlib.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-external-satlib.yml) | `2ee86fcfb4ecd1d739320a946164839dd7f5fe63` | T | 18L |
| [.github/workflows/pnp-external-satlib.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-external-satlib.yml) | `2ee86fcfb4ecd1d739320a946164839dd7f5fe63` | C | 50L |
| [.github/workflows/pnp-focused-sat.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-focused-sat.yml) | `f9c665f84f94b49b6c76a0224f5a766faff9720c` | T | 13L |
| [.github/workflows/pnp-guided-inference.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-guided-inference.yml) | `9ab4f1e045a865f46d44f0be6de2589797102774` | C | 54L |
| [.github/workflows/pnp-hypothesis-synthesis.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-hypothesis-synthesis.yml) | `fcbb0a8ccd8a57b9b76eb08bfc7bde137b97e5af` | T | 8L, 10L, 20L, 22L |
| [.github/workflows/pnp-indexed-rup.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-indexed-rup.yml) | `ce13538baf4344f5c4c0f64d38dba5db10c9fc50` | T | 13L |
| [.github/workflows/pnp-knowledge-library.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-knowledge-library.yml) | `5b34360ce40e6c4929cfb698775fb7c3281d12a2` | C | 44L |
| [.github/workflows/pnp-outcome-engine.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-outcome-engine.yml) | `8772e27dea2bd37dd99f433ba7158b6001023b9d` | T | 6L, 8L, 10L, 16L, 18L, 20L |
| [.github/workflows/pnp-proof-abstraction.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-abstraction.yml) | `8de513797fc973426e38d35b78f3a3ab0fc18933` | C | 40L |
| [.github/workflows/pnp-proof-library-ablation.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-ablation.yml) | `02831c99349a1edafcb27f7fe95a80e31d2f8fc1` | T | 10L, 11L |
| [.github/workflows/pnp-proof-library-ablation.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-ablation.yml) | `02831c99349a1edafcb27f7fe95a80e31d2f8fc1` | C | 35L |
| [.github/workflows/pnp-proof-library-adaptive.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-adaptive.yml) | `82d6b14550b3bf3d5ae604e16f391673fb0991a0` | T | 12L, 13L |
| [.github/workflows/pnp-proof-library-adaptive.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-adaptive.yml) | `82d6b14550b3bf3d5ae604e16f391673fb0991a0` | C | 38L |
| [.github/workflows/pnp-proof-library-admission.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-admission.yml) | `3016bb03b00173bfc6062a935c5163850cc89510` | T | 14L |
| [.github/workflows/pnp-proof-library-admission.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-admission.yml) | `3016bb03b00173bfc6062a935c5163850cc89510` | C | 37L |
| [.github/workflows/pnp-proof-library-budget-scheduler.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-budget-scheduler.yml) | `062f31b6e411d34e3a488d4158b6d6fab55d5d3b` | T | 22L |
| [.github/workflows/pnp-proof-library-budget-scheduler.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-budget-scheduler.yml) | `062f31b6e411d34e3a488d4158b6d6fab55d5d3b` | C | 45L |
| [.github/workflows/pnp-proof-library-canonical.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-canonical.yml) | `afae3b4e25755e36db0bfd812c1e9ba01ab17d12` | T | 15L |
| [.github/workflows/pnp-proof-library-canonical.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-canonical.yml) | `afae3b4e25755e36db0bfd812c1e9ba01ab17d12` | C | 38L |
| [.github/workflows/pnp-proof-library-composite.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-composite.yml) | `88e3f70a77f53348a3490e00ef6280da0e9d6fb3` | T | 12L |
| [.github/workflows/pnp-proof-library-composite.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-composite.yml) | `88e3f70a77f53348a3490e00ef6280da0e9d6fb3` | C | 36L |
| [.github/workflows/pnp-proof-library-failure-cones.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-failure-cones.yml) | `f195a16129e2279a1f7241f688bb566ab4310e2b` | T | 20L |
| [.github/workflows/pnp-proof-library-failure-cones.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-failure-cones.yml) | `f195a16129e2279a1f7241f688bb566ab4310e2b` | C | 44L |
| [.github/workflows/pnp-proof-library-guard-refinement.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-guard-refinement.yml) | `95253264df264c73a91a7e0e1760611486fd05b1` | T | 19L |
| [.github/workflows/pnp-proof-library-guard-refinement.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-guard-refinement.yml) | `95253264df264c73a91a7e0e1760611486fd05b1` | C | 42L |
| [.github/workflows/pnp-proof-library-guarded-paths.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-guarded-paths.yml) | `2c3b7388fccec64a33ed7b3f9c8415dbbdda2a6d` | T | 21L |
| [.github/workflows/pnp-proof-library-guarded-paths.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-guarded-paths.yml) | `2c3b7388fccec64a33ed7b3f9c8415dbbdda2a6d` | C | 45L |
| [.github/workflows/pnp-proof-library-guarded-portfolio.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-guarded-portfolio.yml) | `4733b17cfbbad4a81e466abd349c234de04a9cf1` | T | 22L |
| [.github/workflows/pnp-proof-library-guarded-portfolio.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-guarded-portfolio.yml) | `4733b17cfbbad4a81e466abd349c234de04a9cf1` | C | 45L |
| [.github/workflows/pnp-proof-library-incidence.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-incidence.yml) | `ee899edb2639e3cdad928bc7efdf0708adc7c696` | T | 15L |
| [.github/workflows/pnp-proof-library-incidence.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-incidence.yml) | `ee899edb2639e3cdad928bc7efdf0708adc7c696` | C | 38L |
| [.github/workflows/pnp-proof-library-learned-gate.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-learned-gate.yml) | `917411bbac2140694f98d0bdf32c0ddc195be2d0` | T | 23L, 24L |
| [.github/workflows/pnp-proof-library-learned-gate.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-learned-gate.yml) | `917411bbac2140694f98d0bdf32c0ddc195be2d0` | C | 48L |
| [.github/workflows/pnp-proof-library-lemma-macros.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-lemma-macros.yml) | `addb62b1510ba9657062de8c0b90ff48f7c6c836` | T | 19L |
| [.github/workflows/pnp-proof-library-lemma-macros.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-lemma-macros.yml) | `addb62b1510ba9657062de8c0b90ff48f7c6c836` | C | 42L |
| [.github/workflows/pnp-proof-library-memo.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-memo.yml) | `0e381f83e0b32eaeb217800658c6ad2f94d1091b` | T | 15L |
| [.github/workflows/pnp-proof-library-memo.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-memo.yml) | `0e381f83e0b32eaeb217800658c6ad2f94d1091b` | C | 38L |
| [.github/workflows/pnp-proof-library-orbit-split.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-orbit-split.yml) | `750369f96378892a5a48718a952cb80bfe46333a` | T | 18L |
| [.github/workflows/pnp-proof-library-orbit-split.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-orbit-split.yml) | `750369f96378892a5a48718a952cb80bfe46333a` | C | 41L |
| [.github/workflows/pnp-proof-library-parameterized.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-parameterized.yml) | `dbc98fb491abc1860f251e6a485db9fb107f16a0` | T | 9L |
| [.github/workflows/pnp-proof-library-parameterized.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-parameterized.yml) | `dbc98fb491abc1860f251e6a485db9fb107f16a0` | C | 33L |
| [.github/workflows/pnp-proof-library-portfolio.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-portfolio.yml) | `dbc7a4097551a1d43af1575efb12cfbc29db14ee` | T | 14L |
| [.github/workflows/pnp-proof-library-portfolio.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-portfolio.yml) | `dbc7a4097551a1d43af1575efb12cfbc29db14ee` | C | 38L |
| [.github/workflows/pnp-proof-library-signed-horn.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-signed-horn.yml) | `657b541e1a49941b2dcaec59e349e60681d6669c` | T | 11L |
| [.github/workflows/pnp-proof-library-signed-horn.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library-signed-horn.yml) | `657b541e1a49941b2dcaec59e349e60681d6669c` | C | 35L |
| [.github/workflows/pnp-proof-library.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library.yml) | `789b2f5d1bb716d9360533b565a37c4f90cb1dc8` | T | 10L, 11L |
| [.github/workflows/pnp-proof-library.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-proof-library.yml) | `789b2f5d1bb716d9360533b565a37c4f90cb1dc8` | C | 35L |
| [.github/workflows/pnp-recursive-frontier.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-recursive-frontier.yml) | `69b8e8f75c82c163c6fc965ed03ddd97c4bab292` | C | 43L |
| [.github/workflows/pnp-semantic-implication.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-semantic-implication.yml) | `dbfb6cc190a1a741ba19af3df4e4467c7a427c7d` | C | 50L |
| [.github/workflows/pnp-v18-budgeted-frontier.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-v18-budgeted-frontier.yml) | `b5b172fa24b7fb1a7dac8a58fdd52f7e9a38ccde` | I | 35L, 36L, 37L |
| [.github/workflows/pnp-v18-frozen-external.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-v18-frozen-external.yml) | `15874c479d7b47993e5e649459beea0472422552` | F | 58L, 59L, 60L |
| [.github/workflows/pnp-v18-general-fallback.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-v18-general-fallback.yml) | `07347d1fb4b4cde5b4ae16241815d09d6eba4342` | T | 25L, 26L, 29L |
| [.github/workflows/pnp-v18-independent-frontier.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-v18-independent-frontier.yml) | `c1eff4d03c02fa3e07fa7dcc9904b7d67676292d` | I | 31L, 32L, 33L |
| [.github/workflows/pnp-v18-matching-frontier.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-v18-matching-frontier.yml) | `fbbda70c14329fd2dd60ecae4d8a7c8cc63e7b24` | I | 30L, 31L, 32L |
| [.github/workflows/pnp-v18-multifamily.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-v18-multifamily.yml) | `3ce29ab43bbc6023542e8b2cbd0bc01e3121061d` | T | 17L |
| [.github/workflows/pnp-v18-near-hall.yml](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/.github/workflows/pnp-v18-near-hall.yml) | `d4f33f4f020cc79581f7a814a24086015b6ed127` | T | 27L, 28L, 31L |
| [docs/research/PNP_UNIFIED_DISCOVERY_V18_BASELINE_AUDIT.md](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/docs/research/PNP_UNIFIED_DISCOVERY_V18_BASELINE_AUDIT.md) | `0e0c4c608c682520b8e4a8070af4a860b312a42e` | H | 76L, 78L |
| [tests/independent_pnp_v18_budgeted_frontier.py](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/tests/independent_pnp_v18_budgeted_frontier.py) | `cfba35ab7499e04ec46188b2ca6e0ed21bc446e9` | I | 15A, 15L, 16A, 16L, 20A, 20L |
| [tests/independent_pnp_v18_external_probe.py](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/tests/independent_pnp_v18_external_probe.py) | `d561037c5fcbfe03e76dceac055ffe92784301fb` | I | 5A, 10A, 10L, 11A, 11L, 12A, 12L |
| [tests/independent_pnp_v18_frozen_frontier.py](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/tests/independent_pnp_v18_frozen_frontier.py) | `bb799ca7d4056f71596b8e7798fefe51ec62dfbe` | F | 10A, 10L, 11A, 11L, 12A, 12L |
| [tests/independent_pnp_v18_matching_frontier.py](https://github.com/tltmgnt/REMETHEON-AI/blob/c6e5ef75f8ead4887dd5606f7621d7a47167cab6/tests/independent_pnp_v18_matching_frontier.py) | `5604f648522b4548ab8f1fd55ba2c3cf3c01dda9` | I | 15A, 15L, 16A, 16L, 20A, 20L |

## Next acceptance gate

Review the independent evaluation protocols and exact-subject execution evidence without changing the frozen or independent source. Document external compatibility scope separately, including installed-package import identity, CLI forwarding, serialization, external consumers and legacy-only implementations. Keep the 70 bridges and all existing compatibility tests. The 353 legacy-only research implementations are not authorized for deletion or wholesale relocation by this residual reference review. Zero ordinary candidates in this scan is not evidence that no external consumer exists.

No mathematical implementation, formal proof, dataset, workflow, alias or existing test is changed by this review. Alias retirement is not authorized. Production release: HOLD.
