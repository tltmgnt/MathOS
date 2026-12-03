# REMETHEON AI — Dynamic import review

## Evidence and disposition

Reviewed subject: `fd0c9d9b103a4471e6668544b6d7efc2f3ec4581` (PR #704).
Inventory artifact: [15739594669](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47136415134/artifacts/15739594669).
The downloaded ZIP was independently SHA-256 checked against the published digest:
`03282fd93fe88ba45c142387df43fa4aac88889f84d08369de821c6cf335797d`.

The inventory contains 199 raw findings: 102 literal references, 13 absolute imports and 84 unresolved dynamic-import signals. All 1,379 tracked Python files and all 353 legacy-only research Python files were scanned; no scan errors were reported. The [inventory job](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47136415134/job/144359613357) passed 13 tests, including documented CLI examples, trigger coverage and CLI help compatibility.

This is a source-pinned, read-only classification of the 84 reported call sites, not a replacement for the scanner or a runtime dependency certification. Site counts are not target-module counts.

| Class | Meaning | Sites | Disposition |
| --- | --- | ---: | --- |
| I | Explicit legacy bridge identity/compatibility test | 44 | Preserve |
| X | Cross-consumer test using a reviewed legacy research bridge | 16 | Review for canonical conversion; not modified here |
| L | Test of three still-legacy-only research implementations | 1 | Preserve until their independent migration |
| C | Canonical test import with finite literal targets | 22 | Preserve |
| D | Canonical runtime dispatch using a finite source-declared mapping | 1 | Preserve; runtime mutation and execution not certified |
| | Total | 84 | All observed sites classified |

Of the 84 sites, 83 occur in tests and one in runtime implementation. The 44 explicit bridge sites include 42 research sites and two core sites; the 22 canonical test sites include 20 namespace tests, one core site and one SATLIB manifest site.

The runtime site is guarded by membership in `GENERATED` and concatenates a fixed canonical memory prefix with a mapping value. Its seven source-declared destinations are listed below. The mapping is an ordinary mutable Python dictionary, not an immutable security boundary: the review does not prove that it cannot be mutated at runtime. No unbounded legacy runtime destination was observed in this signal set.

The three targets at namespace-test line 588 are present in the inventory's legacy-only file list and are not research compatibility aliases. The X sites are distinct from direct bridge identity assertions; their test coverage purpose should be checked before canonicalizing them. Neither class is counted as a production legacy runtime dependency.

## Source-pinned call-site ledger

Legacy research denotes the former package name followed by the research subpackage; legacy core denotes its root. Names in the target column are relative to the namespace column. The ledger deliberately separates the namespace from module names so it does not manufacture new operational reference hits in the text scanner. Repeated identical destinations within one loop are listed once.

### tests/test_remetheon_research_namespace.py

[Source at reviewed subject](https://github.com/tltmgnt/REMETHEON-AI/blob/fd0c9d9b103a4471e6668544b6d7efc2f3ec4581/tests/test_remetheon_research_namespace.py) · blob `f4a57e5ab5cb39dff50e5a4404cd457a7e614512`

| Line | Class | Namespace | Source-declared target names |
| ---: | --- | --- | --- |
| 26 | C | remetheon.verify | `rup`, `bounded_dpll` |
| 31 | C | remetheon.proof_analysis | `gap_analysis`, `research_cost`, `tga_engine`, `runner` |
| 36 | C | remetheon.research | `atga_repair`, `atga_execute`, `atga_release`, `interface_gaps` |
| 44 | C | remetheon.memory | `store`, `registry`, `theorem_memory`, `research_cli` |
| 112 | C | remetheon | `efo`, `efo_integration`, `evidence_gap`, `proof_review`, `proof_review_benchmark`, `r3b`, `r3b_report`, `tga_lean_bridge`, `tga_theorem`, `validation` |
| 150 | C | remetheon.research | `pnp_color_domain`, `pnp_color_domain_external`, `pnp_color_domain_internal`, `pnp_color_domain_portfolio`, `pnp_coloring_external`, `pnp_coloring_internal`, `pnp_coloring_portfolio`, `pnp_coloring_repair`, `pnp_domain_first_controls`, `pnp_domain_first_external`, `pnp_domain_first_internal`, `pnp_domain_first_portfolio`, `pnp_focused_sat`, `pnp_focused_sat_controls`, `pnp_focused_sat_external`, `pnp_focused_sat_internal`, `pnp_focused_sat_portfolio`, `pnp_indexed_rup_internal`, `pnp_indexed_rup_external`, `pnp_indexed_rup_portfolio`, `pnp_bucket_cdcl_internal`, `pnp_bucket_cdcl_external`, `pnp_bucket_cdcl_portfolio`, `pnp_indexed_rup`, `pnp_bucket_cdcl`, `pnp_v18_general_fallback`, `pnp_v18_near_hall_portfolio`, `pnp_near_hall_model`, `pnp_hall_shared_index`, `pnp_v18_multifamily`, `pnp_bounded_matching`, `pnp_hall_witness_memory`, `pnp_hall_library_router`, `pnp_signed_hall_subsystem`, `pnp_hall_rectangular_embedding`, `pnp_hall_embedding_search`, `pnp_hall_certificate`, `pnp_hall_frontier`, `pnp_hall_portfolio`, `pnp_matching_certificates`, `pnp_budgeted_structural_v18`, `pnp_unified_discovery_v18`, `pnp_unified_discovery_frontier_v18`, `pnp_learned_routing_v19`, `pnp_learned_routing_frontier_v19`, `pnp_conflict_learning`, `pnp_conflict_portfolio`, `pnp_conflict_frontier`, `pnp_xor_subsystem`, `pnp_xor_portfolio`, `pnp_xor_frontier`, `pnp_native_xor_conflict`, `pnp_native_xor_portfolio`, `pnp_native_xor_frontier`, `pnp_incremental_xor_state`, `pnp_incremental_xor_frontier`, `pnp_affine_projected`, `pnp_affine_projected_portfolio`, `pnp_affine_projected_frontier` |
| 187 | I | legacy research | `pnp_structural_kernel` |
| 206 | I | legacy research | `pnp_unified_portfolio` |
| 214 | I | legacy research | `pnp_evidence_benchmark` |
| 222 | I | legacy research | `pnp_evidence_scheduler` |
| 230 | I | legacy research | `pnp_failure_synthesis` |
| 238 | I | legacy research | `pnp_outcome_engine` |
| 246 | I | legacy research | `pnp_outcome_registry` |
| 254 | I | legacy research | `pnp_resolution_refutation` |
| 265 | I | legacy research | `pnp_certificate_routes` |
| 276 | I | legacy research | `pnp_triple_parity` |
| 290 | I | legacy research | `pnp_constraint_algebra` |
| 304 | I | legacy research | `pnp_compositional` |
| 318 | I | legacy research | `pnp_recursive_separators` |
| 334 | I | legacy research | `pnp_reduction_portfolio` |
| 352 | C | remetheon.research | `pnp_certificate_routes`, `pnp_triple_parity`, `pnp_constraint_algebra`, `pnp_compositional`, `pnp_recursive_separators`, `pnp_reduction_portfolio` |
| 364 | C | remetheon.research | `pnp_recursive_frontier`, `pnp_algebra_frontier` |
| 365 | I | legacy research | `pnp_recursive_frontier`, `pnp_algebra_frontier` |
| 378 | C | remetheon.research | `pnp_external_satlib`, `pnp_external_satlib_reference`, `pnp_external_satlib_frontier` |
| 382 | I | legacy research | `pnp_external_satlib`, `pnp_external_satlib_reference`, `pnp_external_satlib_frontier` |
| 399 | C | remetheon.research | `pnp_coloring_external`, `pnp_focused_sat_external`, `pnp_indexed_rup_external`, `pnp_domain_first_external`, `pnp_bucket_cdcl_external`, `pnp_color_domain_external` |
| 408 | I | legacy research | `pnp_adaptive_decision`, `pnp_adaptive_frontier` |
| 429 | I | legacy research | `pnp_certified_learning`, `pnp_learning_frontier` |
| 455 | I | legacy research | `pnp_proof_abstraction`, `pnp_abstraction_frontier` |
| 474 | I | legacy research | `pnp_proof_library`, `pnp_library_frontier` |
| 496 | I | legacy research | `pnp_knowledge_library`, `pnp_knowledge_frontier` |
| 509 | X | legacy research | `pnp_analogy` |
| 510 | X | legacy research | `pnp_semantic_implication` |
| 519 | I | legacy research | `pnp_analogy`, `pnp_analogy_frontier` |
| 533 | X | legacy research | `pnp_semantic_implication`, `pnp_guided_inference`, `pnp_semantic_frontier` |
| 542 | I | legacy research | `pnp_semantic_implication`, `pnp_semantic_frontier` |
| 555 | X | legacy research | `pnp_guarded_paths` |
| 556 | X | legacy research | `pnp_guided_inference` |
| 557 | X | legacy research | `pnp_guided_frontier` |
| 570 | I | legacy research | `pnp_guided_inference`, `pnp_guided_frontier` |
| 588 | L | legacy research | `pnp_cross_model_frontier`, `pnp_growing_width_frontier`, `pnp_inference_complexity` |
| 597 | I | legacy research | `pnp_guarded_paths`, `pnp_guarded_paths_frontier` |
| 611 | X | legacy research | `pnp_guarded_library_portfolio`, `pnp_budget_scheduler` |
| 616 | X | legacy research | `pnp_learned_gate_frontier`, `pnp_budget_scheduler_frontier`, `pnp_guarded_library_portfolio_frontier` |
| 627 | I | legacy research | `pnp_guarded_library_portfolio`, `pnp_guarded_library_portfolio_frontier` |
| 652 | I | legacy research | `pnp_budget_scheduler`, `pnp_budget_scheduler_frontier` |
| 669 | X | legacy research | `pnp_learned_gate` |
| 670 | X | legacy research | `pnp_learned_gate_frontier` |
| 683 | I | legacy research | `pnp_learned_gate`, `pnp_learned_gate_frontier` |
| 708 | I | legacy research | `pnp_library_adaptive`, `pnp_library_adaptive_frontier` |
| 732 | I | legacy research | `pnp_library_admission`, `pnp_library_admission_frontier` |
| 750 | C | remetheon.research | `pnp_guarded_paths_frontier`, `pnp_learned_gate_frontier`, `pnp_budget_scheduler_frontier`, `pnp_guarded_library_portfolio_frontier` |
| 760 | I | legacy research | `pnp_library_canonical`, `pnp_library_canonical_frontier` |
| 774 | C | remetheon.research | `pnp_learned_gate_frontier`, `pnp_guarded_paths_frontier`, `pnp_budget_scheduler_frontier`, `pnp_guarded_library_portfolio_frontier` |
| 776 | X | legacy research | `pnp_library_orbit_split` |
| 785 | I | legacy research | `pnp_library_orbit_split`, `pnp_library_orbit_split_frontier` |
| 802 | C | remetheon.research | `pnp_learned_gate_frontier`, `pnp_guarded_paths_frontier`, `pnp_budget_scheduler_frontier`, `pnp_guarded_library_portfolio_frontier` |
| 805 | X | legacy research | `pnp_library_failure_cones_frontier` |
| 814 | I | legacy research | `pnp_library_incidence`, `pnp_library_incidence_frontier` |
| 839 | I | legacy research | `pnp_library_failure_cones`, `pnp_library_failure_cones_frontier` |
| 871 | I | legacy research | `pnp_library_lemma_macros`, `pnp_library_lemma_macros_frontier` |
| 897 | I | legacy research | `pnp_library_guard_refinement`, `pnp_library_guard_refinement_frontier` |
| 919 | C | remetheon.research | `pnp_learned_gate_frontier`, `pnp_guarded_paths_frontier`, `pnp_budget_scheduler_frontier`, `pnp_library_lemma_macros_frontier`, `pnp_guarded_library_portfolio_frontier` |
| 927 | I | legacy research | `pnp_library_memo`, `pnp_library_memo_frontier` |
| 951 | I | legacy research | `pnp_library_ablation` |
| 983 | C | remetheon.research | `pnp_library_failure_cones`, `pnp_library_admission`, `pnp_library_guard_refinement`, `pnp_library_lemma_macros`, `pnp_library_memo_frontier`, `pnp_library_adaptive_frontier`, `pnp_learned_gate_frontier`, `pnp_guarded_paths_frontier`, `pnp_library_canonical_frontier`, `pnp_library_admission_frontier`, `pnp_library_incidence_frontier`, `pnp_budget_scheduler_frontier`, `pnp_library_orbit_split_frontier`, `pnp_library_lemma_macros_frontier`, `pnp_library_failure_cones_frontier`, `pnp_library_guard_refinement_frontier`, `pnp_guarded_library_portfolio_frontier` |
| 991 | I | legacy research | `pnp_implication_paths`, `pnp_implication_paths_frontier` |
| 1009 | X | legacy research | `pnp_composite_paths` |
| 1015 | C | remetheon.research | `pnp_guarded_paths_frontier`, `pnp_learned_gate_frontier`, `pnp_budget_scheduler_frontier`, `pnp_library_orbit_split_frontier` |
| 1024 | I | legacy research | `pnp_signed_horn`, `pnp_signed_horn_frontier` |
| 1051 | C | remetheon.research | `pnp_library_memo_frontier`, `pnp_learned_gate_frontier`, `pnp_guarded_paths_frontier`, `pnp_library_canonical_frontier`, `pnp_library_incidence_frontier`, `pnp_budget_scheduler_frontier`, `pnp_library_orbit_split_frontier`, `pnp_library_lemma_macros_frontier`, `pnp_library_failure_cones_frontier`, `pnp_library_guard_refinement_frontier`, `pnp_guarded_library_portfolio_frontier` |
| 1053 | X | legacy research | `pnp_schema_portfolio_frontier` |
| 1061 | I | legacy research | `pnp_composite_paths`, `pnp_composite_paths_frontier` |
| 1085 | C | remetheon.research | `pnp_guarded_library_portfolio`, `pnp_budget_scheduler` |
| 1096 | C | remetheon.research | `pnp_learned_gate_frontier`, `pnp_guarded_paths_frontier`, `pnp_budget_scheduler_frontier`, `pnp_library_orbit_split_frontier`, `pnp_library_lemma_macros_frontier`, `pnp_library_failure_cones_frontier`, `pnp_library_guard_refinement_frontier`, `pnp_guarded_library_portfolio_frontier` |
| 1098 | X | legacy research | `pnp_schema_portfolio` |
| 1101 | X | legacy research | `pnp_schema_portfolio_frontier` |
| 1109 | I | legacy research | `pnp_schema_portfolio`, `pnp_schema_portfolio_frontier` |
| 1146 | C | remetheon.research | `pnp_library_memo_frontier`, `pnp_guarded_paths_frontier`, `pnp_learned_gate_frontier`, `pnp_library_canonical_frontier`, `pnp_library_incidence_frontier`, `pnp_library_orbit_split_frontier`, `pnp_budget_scheduler_frontier`, `pnp_library_lemma_macros_frontier`, `pnp_library_guard_refinement_frontier`, `pnp_guarded_library_portfolio_frontier`, `pnp_library_failure_cones_frontier` |

### tests/test_remetheon_core.py

[Source at reviewed subject](https://github.com/tltmgnt/REMETHEON-AI/blob/fd0c9d9b103a4471e6668544b6d7efc2f3ec4581/tests/test_remetheon_core.py) · blob `641800374d92f8bc7e42a943274265b6e03e03d8`

| Line | Class | Namespace | Source-declared target names |
| ---: | --- | --- | --- |
| 32 | I | legacy core | `math_engine`, `agents`, `core`, `ai_engine`, `cli`, `web` |
| 33 | C | remetheon | `math_engine`, `agents`, `core`, `ai_engine`, `cli`, `web` |
| 34 | I | legacy core | `core` |

### tests/test_pnp_external_satlib.py

[Source at reviewed subject](https://github.com/tltmgnt/REMETHEON-AI/blob/fd0c9d9b103a4471e6668544b6d7efc2f3ec4581/tests/test_pnp_external_satlib.py) · blob `a2900b3fc81fa1bee83847b229ef9af616e105db`

| Line | Class | Namespace | Source-declared target names |
| ---: | --- | --- | --- |
| 71 | C | remetheon.research | `pnp_coloring_external`, `pnp_indexed_rup_external`, `pnp_bucket_cdcl_external`, `pnp_color_domain_external`, `pnp_domain_first_external`, `pnp_focused_sat_external` |

### remetheon/memory/kernel_composition.py

[Source at reviewed subject](https://github.com/tltmgnt/REMETHEON-AI/blob/fd0c9d9b103a4471e6668544b6d7efc2f3ec4581/remetheon/memory/kernel_composition.py) · blob `3dbc40e8e17679de4348725bd1920321d108fd40`

| Line | Class | Namespace | Source-declared target names |
| ---: | --- | --- | --- |
| 386 | D | remetheon.memory | `kernel_algebraic`, `kernel_root_cover`, `kernel_univariate_qe`, `kernel_parameter_witnesses`, `kernel_dependent_strategies`, `kernel_implicit_root_strategies`, `kernel_parameter_partitions` |

## Next audit gate

Retain raw findings for backward-comparable inventory statistics. Add a separate bounded classification layer with source evidence, explicit finite target sets, unknown fallback, and regressions for concatenation, finite tuple iteration, dictionary dispatch, ambiguous rebinding, unsupported expressions and relative imports. Never suppress a signal merely because it originates in a test. Any source change must invalidate stale classifications.

This review does not authorize alias retirement, alter test or implementation code, certify full runtime equivalence, or approve production release. Independent evaluation and external compatibility remain outstanding. Release disposition: HOLD.
