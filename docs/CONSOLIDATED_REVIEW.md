# Consolidated development review

This branch preserves both development histories with a two-parent merge
of PR #701 head 94e37671c7fd9721ebd0f9def4f010ee4c958365 and PR #700 head
21494dae5e3b82f31d8aaa2f78d3a3474df7ed20. It does not change main.

## Distinct evidence scopes

The synthesis and isolated feature fixtures intentionally exercise a
pre-workspace baseline. The exact historical replay uses the retained
pre-feature commit 70ed2945a47a79d0eb441f801058d867db210553. Its browser
report is historical candidate evidence only. The installed-workspace
browser report is a separate schema, bound to the exact clean combined
commit/tree and requiring all sixteen installed interaction scenarios
and twelve timing samples. The release auditor now requires the latter
rather than treating historical synthesis as installed acceptance.
Reports remain consistency checks, not authenticated runner evidence.

## Identity migration

The identity-migration workflow creates an actual proposed tracked-tree
rename patch in a disposable worktree, retains its exact input plan,
diff statistics and residual text/path lists, and checks patch
applicability against the original checkout. It has read-only repository
permissions and never pushes the migration. The reviewed-residual
override is used only to construct this isolated candidate; it does not
authorize publication or certify that the protected records are safe to
rename. The resulting patch requires review, application in a separate
branch and complete post-migration compatibility checks. Binary records,
legal notices and protected evidence require independent handling.

Legacy protocol schemas, pinned external compatibility, research records,
document contents and public import compatibility require deliberate
migration decisions. Do not modify signed evidence or its claimed
digests silently. Preserve historical Git commits.

## Release boundary

The combined implementation is a draft. Full Python, Node, isolated
TopoRepair and browser validation has not been observed passing.
The migration candidate is not yet applied to the active combined tree.
Independent acceptance and authorization remain outstanding. HOLD.

The installed workspace now resides in `remetheon/workspace.py` and adjacent assets and helper modules. The historical synthesis fixture and older research core still use their original technical namespace until coordinated migration; this is a partial namespace migration, not complete removal.

### Core namespace migration batch

The canonical implementation of the six core modules now lives in `remetheon`: mathematical engine, agents, AI engine, core, CLI and web entry point. Transitional imports preserve existing research consumers and legacy model configuration while they migrate. The historical candidate fixtures read their original source bytes from the pinned pre-feature commit, not the new compatibility imports. The full-tree migration planner flags these bridges for manual review, retaining its ordinary collision rejection.

The previous exact-subject migration run generated 1,876 proposed changes, zero residual legacy filenames and 55 manual-review records. The patch has not been applied to the branch. Native HTTP and candidate execution passed on that earlier subject; the Chromium job failed before executing any scenarios because of runner sandbox availability. Browser jobs now request an Ubuntu 22.04 runner and explicitly test unprivileged user namespaces; sandboxing remains required. New-subject tests remain pending.

### Formal verification and Millennium Ω migration

The six files comprising the bounded SAT/RUP verification package and
Millennium Ω framework are now relocated to `remetheon.verify` and
`remetheon.millennium_omega`. Their active Python consumers, tests,
workflow filters and documented launch paths have been updated; no
duplicate implementation or compatibility shim is retained for these
two subpackages. Existing serialized research packet schema identifiers
and proof-status fields are intentionally preserved as historical
protocol identities. No prior evidence is re-signed, and no proof is
promoted.

The downloaded identity migration archive for subject
`7f5c6a394d59cd19d7debfdfc7a3ffc9188a119c` was inspected directly.
Its ZIP SHA-256 matches the workflow artifact metadata
(`184d1242433d1ad2c2f150ad12c60bd3a09f29c02361ee4f58c9b67f66789cc3`);
the inventory digest was recomputed and the applied plan is identical.
The 55 manual review entries consist of 40 documents, ten historical
evidence files and five digest/signature-bearing records. This older
patch must not be applied blindly to a different subject. The selected
migration was reconstructed against the current committed tree instead.

The remaining proof-analysis, memory and research packages still need
coordinated consumer migration. Existing historical identifiers are not
a claim of complete branding removal. Validation of this commit is
required; HOLD.

The bounded finite XOR engine and its workflows/test were also relocated to `remetheonx`. Both registry JSON blobs are unchanged; the proposal workflow retains its existing main-only, human-review boundary. Historical daily research logs retain original names and commands for provenance. Active consumers and reference documentation were updated; rerun the finite-prover and memory regression workflows before accepting this migration.

### Proof-analysis dependency migration

All eleven proof-analysis Python files have moved into `remetheon/proof_analysis` without retaining the old package directory. The previous migration inventory identified 149 external consumer files, including 28 memory modules, 49 research modules, 16 workflows, 35 tests, five scripts and 16 documentation/register files. Their package import paths and source references have been migrated together. The inventory was generated for an earlier subject; fresh whole-tree reference scanning and runtime validation remain required. The proof-analysis schema identifiers and mathematical logic remain unchanged; new source path references may change derived report digests. Retained evidence is not re-signed or promoted. The mathematical memory and broader research package directories themselves are not yet relocated.

### Mathematical memory migration

All 102 mathematical memory package files are now located under `remetheon/memory`. The earlier archived migration inventory was used to identify 294 external consumer files; the exact staged tree comparison confirms changes to 79 research modules, 118 top-level tests, ten faculty-review files, 14 workflows, 12 scripts, 60 portfolio files and the research catalog. The migration removes the old memory package without a duplicate implementation or import hook. New namespace tests check tracked active-source imports and representative canonical module imports. Historical serialized schema identifiers, existing database defaults, proof records and Git history remain unchanged; regenerated reports may reference new source paths. The inventory is older than the current subject, so new full-tree and runtime tests remain required. The remaining research package and transitional core imports are not yet migrated. HOLD.

The namespace regression suite also checks literal dynamic imports, mock targets, workflow command/path references and the retained lemma database default. This is a static migration check plus representative import tests; it is not proof of complete runtime compatibility.

### Resume: migration collision remediation

The exact committed memory-migration subject `b802a4d33db35d63aba84385356b03d942d532a7` contains all 102 canonical memory files and no tracked files in the old memory directory. The native HTTP workflow passed canonical imports, HTTP, privacy, all editor/tutor/proof/practice/evidence tests, OCR contract checks and migration planner unit tests before the whole-tree inventory failed on a duplicate destination for the original core regression test and new canonical core test. Both suites are retained: `tests/test_remetheon_core_regression.py` and `tests/test_remetheon_core.py`. Six other older test filenames and two roadmap filenames have also been renamed; direct workflow and documentation references updated. The browser job was cancelled after successful user-namespace preflight, so actual browser scenarios remain unconfirmed. The earlier ATGA candidate execution succeeded on that exact subject. Current changes require fresh CI. The remaining 511 research files and transitional imports are not yet migrated; release HOLD.

### Resumed validation corrections

The memory relocation and namespace regression tests are present. At subject 462c8c88c019519d018e624a80f7ab9422e8dd09 the native HTTP and logic suites passed before the rename inventory failed on a core test filename collision. The concurrent test rename resolves that collision without dropping either suite. Chromium started with sandboxing enabled but interaction assertions failed. The capture script's undefined document alias is corrected. Browser failure reports retain fixture line/function and blocked-request/page-error counts without learner payloads. The ATGA benchmark executed 77 tests with one dashboard failure; the patch-privacy fixture now tests a unique sentinel rather than the public word private, and benchmark errors identify failing tests without traceback text. These fixes require fresh CI; HOLD.

### Standalone verification and reasoning migration

The memory migration was already committed on the resumed branch at subject
`3e00454da382213bac0d3cc5f51fac2dd0e4a9c9`: all 102 memory files reside in
the canonical namespace. Its completed identity migration artifact
(15674049562) has ZIP SHA-256
`220750443f75f75a3975da6999ce098494544262ebfb9b9b24c9069a8c2b55e4`.
The inventory digest was independently recomputed. The candidate records
1,710 proposed changes, 62 manual-review entries, seven residual name paths
and 18 residual text files; this full candidate remains unapplied.

Ten additional standalone modules (EFO and its integration, evidence gap,
proof review and benchmark, R3B and report, TGA Lean bridge and finite theorem
prover, and external validation) have been relocated to `remetheon/`.
Direct imports and active command/path references identified in the current
inventory were updated; the new finite theorem module resolves its relative
proof-analysis imports in the canonical package. Historical protocol/version
strings and proof records have not been deliberately rewritten. Namespace
regression checks cover imports and tracked-source references. Full runtime
validation and the remaining research package migration are still required.
No merge or release authorization. HOLD.

### ATGA-R namespace migration

The 20 ATGA-R/interface-gap files, including static assets and the historical pre-feature workspace templates, now reside in `remetheon/research`. The corresponding tests, installed-workspace browser harness, workflow filters and module commands use the canonical namespace. Historical baseline source paths and serialized evidence schemas remain unchanged. The broader research package is still partially migrated; fresh validation and independent acceptance remain required. Release HOLD.

### PNP research namespace migration (coloring and focused SAT)

Seventeen Python modules covering coloring repair, color-domain routing, domain-first inference and focused SAT are relocated to `remetheon/research`. Four remaining indexed-RUP and bucket-CDCL consumers now import their relocated dependencies through the canonical namespace; four direct test suites and six workflows have been updated. The new modules explicitly import still-unmigrated dependencies from the previous package, rather than relying on broken relative imports. The held-out JSON manifests remain at their original locations and are read via the existing corpus module location. Their bytes, frozen evaluation subject constraints and evidence identifiers are not altered. The full research migration remains incomplete; the dependency search uses an earlier inventory and default-branch code search plus exact-head source inspection, and cannot prove absence of other callers. A tracked-source AST/reference check is added to detect missed incoming imports. Run the relevant PNP workflows and full namespace regression suite on this exact commit before accepting it. Frozen historical benchmark workflows that require the original source tree must remain scoped to that original subject; do not weaken their checks to pass on the migrated tree. HOLD.

### PNP indexed-RUP adapter migration

The indexed-RUP internal and external replay adapters and portfolio now reside in `remetheon/research`. The legacy indexed-RUP kernel and held-out manifest remain in place; the canonical external adapter resolves the manifest via the existing corpus module and invokes its own canonical worker entry point. The three bucket-CDCL consumers, indexed-RUP tests, workflow commands and namespace regression checks are updated. The historical schemas and held-out manifest bytes are unchanged. Consumer discovery used the preceding inventory, default-branch search and exact-head source inspection; complete runtime validation and whole-tree residual review remain pending. Release HOLD.

### PNP bucket-CDCL adapter migration

The bucket-CDCL internal and external replay adapters and research portfolio now reside in `remetheon/research`. The indexed-RUP and bucket-CDCL solver kernels and held-out manifests remain at their previous locations. The canonical external adapter uses the existing corpus module to locate the unchanged manifest and invokes its canonical worker entry point. Four canonical coloring/domain consumers, the bucket-CDCL unit test, the external v18 probe import, four workflow path filters and the namespace regression test are updated. The frozen v18 subject and digest checks, schema identifiers and manifest bytes are not changed. Consumer discovery used the earlier migration archive, default-branch code search and exact-head source inspection, not a fresh exhaustive scan. Runtime and independent acceptance remain pending. Release HOLD.

### Indexed-RUP and bucket-CDCL solver kernel migration

Both solver kernels now reside in `remetheon/research`; the source changes in these two files are strictly import namespace substitutions, with non-import lines unchanged. Thirteen identified Python consumers, five workflow trigger definitions, the open-items source pointer and namespace regression coverage are updated. The held-out manifests, frozen v18 evaluation manifest, schema identifiers and proof records remain in place. The frozen external evaluation workflow still enforces its exact original research-source diff gate; that gate cannot certify the migrated tree and must be evaluated against an appropriate historical subject separately. No gate has been relaxed. Consumer discovery is based on default-branch search and exact-head source inspection, not exhaustive full-tree runtime validation. Release HOLD.

### PNP v18 routing namespace migration

The general certified fallback and near-Hall portfolio are now canonical research modules. Only their dependency import paths are changed; non-import source lines are identical. Three independent probe import sets and two current-subject workflow filters are updated, with namespace regression coverage extended. The historical frozen external workflow and all evaluation manifest bytes and digest constraints are retained. Its original-tree gate remains a known blocker on a renamed subject and must not be waived. The identified consumers were checked against the exact head, but exhaustive runtime validation remains pending. Release HOLD.

### Hall model recovery, shared indexing and multifamily migration

Near-Hall model recovery, shared Hall indexing and v18 multifamily reasoning now reside in `remetheon/research`. Only dependency imports change in the three relocated modules; all non-import source lines remain identical. Two canonical portfolios, four independent probe import sets, four current-subject workflow filters and namespace regression coverage are updated. The shared Hall-memory wire identifier remains unchanged. Bounded matching and other Hall dependencies remain in the legacy research directory until their broader consumer migration is coordinated. No frozen evidence manifest, digest constraint or historical workflow gate is altered. Consumer discovery used default-branch search and exact-head inspection, not an exhaustive runtime scan. Release HOLD.

### Bounded mathematical matching namespace migration

The bounded matching implementation now resides in `remetheon/research/pnp_bounded_matching.py`. Its Git blob is identical to the former implementation, preserving every source byte. Fifteen identified consumers across mathematical memory, research and tests now use the canonical import; eleven current-subject workflow path filters, namespace regression coverage and the active audit source pointer are updated. Historical evidence and frozen external workflow constraints are unchanged. Discovery used default-branch code search and exact-head inspection, not exhaustive whole-tree runtime validation. The frozen external evaluation still requires its original subject. Release HOLD.

### Hall witness memory and library routing migration

The witness-memory implementation is moved byte-for-byte and the library router changes only dependency imports. Nine identified Python consumer files, the active open-items source pointer, namespace regression checks and relevant workflow filters are updated. The previous head's identity migration and native HTTP inventory failed on the known research package initializer destination collision; the planner now retains only the exact known docstring-only pair for manual review, with regression tests for that pair and rejection of unknown conflicts. No initializer is overwritten or deleted. The ATGA-R non-browser benchmark succeeded, but both native browser jobs failed the voice-confirmation fixture at line 269; the browser cause remains under investigation. Historical evidence and frozen subject gates remain unchanged. No runtime pass or full migration claimed. Release HOLD.

### Signed Hall and embedding migration; voice fixture correction

The signed Hall subsystem, rectangular embedding and automatic embedding search are now located in `remetheon/research`. All three Git blobs are retained byte-for-byte. Seven identified dependent Python files, namespace regression coverage and nine workflow definitions are updated. On the preceding head, native HTTP validation passed, including the corrected inventory planner; native browser validation still failed at voice-confirmation. The browser fixture supplied a bare arrow function to add_init_script; it is now explicitly invoked and checks that the mock recognition callback was installed before delivering a transcript. Production voice code, consent, transcript confirmation, readback and stale-result rejection requirements are unchanged. Fresh CI is necessary to verify this fixture correction; no browser success is asserted. Historical manifests, verification gates and both research initializers remain intact. Release HOLD.

### Hall certificates, frontier, portfolio and matching certificates

Four research modules are relocated to `remetheon/research`. Matching certificates retain the identical Git blob; the remaining three change only dependency imports. Seventeen identified external Python consumer files are updated, alongside four principal workflow definitions, the active Hall command documentation and namespace regression coverage. The preceding head's identity migration candidate and ATGA-R cross-repository benchmark both passed. Historical schema strings, evidence manifests and frozen subject gates are unchanged. Dependency discovery used default-branch search and exact-head inspection; exhaustive runtime validation remains outstanding. Release HOLD.

### Budgeted structural reasoning and unified discovery v18

The budgeted structural portfolio, unified discovery solver and unified discovery frontier now reside in `remetheon/research`. Their source changes are limited to dependency imports and the frontier subprocess module name; mathematical search, quota accounting, schemas, certificate replay and frozen synthetic policy/library checks are unchanged. Seven identified external Python consumers, five workflow definitions, active audit documentation and namespace regression coverage are updated. The historical frozen external evaluation gate is unchanged. Dependency discovery used default-branch search and exact-head inspection, not exhaustive whole-tree runtime validation. Release HOLD.

### Learned mathematical routing v19 migration

The learned routing engine and development frontier now reside in `remetheon/research`. Source changes are restricted to dependency imports and the frontier subprocess worker namespace. Calibration selection, frozen gate validation, verification, reporting schemas and evidence replay are unchanged. The learned routing unit test imports, workflow commands and namespace regression coverage are updated; the existing canonical workflow path filter is retained. The historical frozen external evaluation gate remains unchanged. Dependency discovery used default-branch search and exact-head inspection, not exhaustive runtime validation. Release HOLD.

### Certified conflict learning namespace migration

The conflict-learning engine, portfolio and frontier now reside in `remetheon/research`. Source changes are limited to dependency imports; mathematical search, certificate replay, schemas and resource limits are unchanged. Thirteen research consumers, ten existing test suites, namespace regression coverage and fourteen workflow definitions are updated. The preceding head's repository identity migration candidate passed. Historical manifests and the frozen external subject gate remain unchanged. Dependency discovery used default-branch search and exact-head inspection, not exhaustive whole-tree runtime validation. Release HOLD.

### XOR structural reasoning migration

The XOR subsystem, portfolio and frontier now reside in `remetheon/research`. Source changes are limited to dependency imports; mathematical inference, search, schemas, resource accounting and certificate replay are unchanged. Ten research consumers, four existing test suites, namespace regression coverage and nine workflow definitions are updated. Historical manifests and the frozen external subject gate remain unchanged. Dependency discovery used default-branch search and exact-head inspection, not exhaustive whole-tree runtime validation. Release HOLD.

### Native XOR conflict explanations migration

The native XOR conflict engine, portfolio and frontier now reside in `remetheon/research`. Their only source changes are dependency imports. Fifteen identified research consumers, two existing test suites, namespace regression coverage and nine workflow definitions are updated. Mathematical search, certificate replay, schemas and resource limits are unchanged. The affine projected dependencies remain in the legacy namespace until separately migrated. Historical manifests, formal proof sources and the frozen external subject gate are unchanged. Dependency discovery used default-branch search and exact-head inspection, not exhaustive whole-tree runtime validation. Release HOLD.

### Incremental XOR state and frontier migration

The incremental XOR state implementation and research frontier now reside in `remetheon/research`. The state implementation is retained byte-for-byte; frontier changes are limited to dependency imports. Seven identified research consumers, the existing incremental XOR test suite, namespace regression coverage and eight workflow definitions are updated. Mathematical inference, state management, certificate replay, schemas and resource limits are unchanged. Historical manifests, formal proof sources and the frozen external subject gate remain unchanged. Dependency discovery used default-branch search and exact-head inspection, not exhaustive whole-tree runtime validation. Release HOLD.

### Affine projected reasoning migration

The affine projected reasoning engine, portfolio and frontier now reside in `remetheon/research`. Source changes are restricted to dependency imports. Thirteen identified research consumers, the existing affine projected test suite, namespace regression coverage and ten workflow definitions are updated. Mathematical search, inference rules, resource accounting, schemas and certificate replay remain unchanged. Historical manifests, formal proof sources and the frozen external subject gate are unchanged. Dependency discovery used default-branch search and exact-head inspection, not exhaustive whole-tree runtime validation. Release HOLD.

### Shared structural reasoning kernel migration

The CNF structural kernel now resides in `remetheon/research/pnp_structural_kernel.py` with its original Git blob retained byte-for-byte. All 59 previously canonical PNP modules were inspected at the exact prior head; 33 direct consumers now import the canonical kernel. The old source path contains only a transitional module alias, preserving module and exception identity for remaining legacy consumers. Fifteen workflow definitions gain a canonical kernel path trigger. Namespace regression checks enforce canonical imports within the canonical PNP package and module identity across the bridge. The historical subject, formal sources and mathematical inference and resource limits remain unchanged. Default-branch search revealed numerous further consumers; the legacy alias remains until whole-tree dependency and runtime verification permits removal. Release HOLD.

### Unified research portfolio migration

The v10 unified certificate-producing portfolio now resides in `remetheon/research/pnp_unified_portfolio.py`. Source changes are restricted to seven dependency imports; non-import source lines are identical. Proof replay, plan ordering, fingerprinting, resource limits and the historical report schema remain unchanged. Fourteen identified canonical research consumers and fourteen test files use canonical imports. Six workflow definitions gain canonical source triggers. A transitional module alias preserves identity for remaining legacy callers; namespace regression coverage checks alias identity. The six legacy routing dependencies and historical verification sources remain in place. Dependency discovery used default-branch search and exact-head inspection of identified consumers; exhaustive dependency and runtime verification remain outstanding. Release HOLD.

### Reproducible evidence benchmark migration

The v11 evidence benchmark now resides in `remetheon/research/pnp_evidence_benchmark.py`. Six dependency imports were updated; all non-import source lines are identical. Canonical serialization, digests, seeded manifests, report schemas, resource bounds and independent replay logic are unchanged. Twenty-three identified canonical research consumers, ten existing test files and eighteen active workflow definitions were updated. The old module is a transitional alias with a CLI forwarding entry point so remaining legacy imports and commands retain compatibility. Namespace regression coverage checks shared module identity. Four benchmark dependencies remain in the legacy namespace. The frozen external evaluation workflow and historical proof/evidence sources were not modified. Dependency discovery used default-branch search and inspection at the exact prior head; full dependency scanning, runtime validation and independent release acceptance remain outstanding. Release HOLD.

### Evidence-guided scheduler migration

The v12 evidence-guided scheduler now resides in `remetheon/research/pnp_evidence_scheduler.py`. Four dependency imports were updated; all non-import source lines are identical. Policy fitting, deterministic allocation, holdout evaluation, resource limits, report schemas and independent replay are unchanged. Thirty-four identified canonical research consumers, nine existing test files and twenty active workflow definitions were updated. The old module is a transitional alias with CLI forwarding for remaining legacy imports and commands. Namespace regression coverage checks shared module identity. The outcome engine remains a legacy dependency. Frozen external evaluation and historical proof/evidence sources were not modified. Dependency discovery used default-branch search and inspection at the exact prior head; full dependency scanning, runtime validation and independent release acceptance remain outstanding. Release HOLD.

### Failure-directed synthesis migration

The v13 failure-directed synthesis engine now resides in `remetheon/research/pnp_failure_synthesis.py`. Five dependency imports were updated; all non-import source lines are identical. Candidate generation, UNSAT minimization, seeded evaluation, resource bounds, evidence schemas and independent audit logic remain unchanged. Eighteen identified canonical research consumers, seven existing test files and nineteen active workflow definitions were updated. The old module is a transitional alias with CLI forwarding for remaining legacy imports and commands. Namespace regression coverage checks shared module identity. The outcome engine and resolution refutation remain legacy dependencies. Frozen external evaluation and historical proof/evidence sources were not modified. Dependency discovery used default-branch search and inspection at the exact prior head; full dependency scanning, runtime validation and independent release acceptance remain outstanding. Release HOLD.

### Mathematical outcome engine migration

The outcome engine now resides in `remetheon/research/pnp_outcome_engine.py`. Two dependency imports were updated; all non-import source lines are identical. Atomic checkpoint persistence, restart behavior, finite outcome classification, resource accounting, existing public class name and historical report schema remain unchanged. Twenty-one identified canonical research consumers, the outcome-engine tests and its dedicated workflow were updated. Existing broader canonical workflow path filters cover the migrated engine. The former module is a transitional alias with CLI forwarding for remaining legacy imports and commands. Namespace regression coverage checks shared module and class identity. The outcome registry remains a legacy dependency. Frozen external evaluation and formal proof/evidence sources were not modified. Dependency discovery used default-branch search and exact-head inspection; exhaustive dependency scanning, runtime verification and independent release acceptance remain outstanding. Release HOLD.

### Mathematical outcome registry migration

The mathematical outcome registry now resides in `remetheon/research/pnp_outcome_registry.py` using the original Git blob byte-for-byte. All 20 objective identifiers, 12 obligations, acceptance conditions, dependency traversal and unresolved statuses remain unchanged. All 65 previously canonical PNP Python modules were inspected at the exact preceding head; the outcome engine and 19 identified legacy research consumers use canonical registry imports. The outcome tests and dedicated workflow use canonical source references, with regression coverage for all objective decomposition orders and shared module, class, mapping and function identity. The former registry path is a transitional module alias. Frozen external evaluation, formal proof and historical evidence sources are outside the migration scope. Dependency discovery used default-branch search plus exact-head inspection; exhaustive repository-wide dependency scanning, runtime verification and independent release acceptance remain outstanding. Release HOLD.

### Resolution refutation engine migration

The bounded resolution refutation engine now resides in `remetheon/research/pnp_resolution_refutation.py`. Its single structural-kernel import was redirected to the canonical namespace; all other source lines are identical. Resolution inference, trimmed proof DAG construction, independent replay, deterministic strategies, resource limits, unknown-result semantics and historical `mathos-pnp-resolution-dag/1` certificates remain unchanged. All 66 previously canonical PNP Python modules were inspected at the exact preceding head. One canonical consumer, 13 identified legacy research consumers and seven existing test files now use canonical refutation imports. Nine identified active workflow definitions gain canonical source triggers; the existing failure-synthesis workflow already covers canonical PNP modules. Namespace regression coverage checks module, function and exception identity, and the refutation tests include a historical certificate fixture and tamper checks. The old path remains a transitional module alias. Frozen external evaluation, formal proofs and historical evidence are outside the migration scope. Dependency discovery used default-branch search plus exact-head inspection; exhaustive repository-wide dependency scanning, runtime verification and independent release acceptance remain outstanding. Release HOLD.

### Semantic certificate routing migration

The semantic certificate router now resides in `remetheon/research/pnp_certificate_routes.py`. Its single structural-kernel import was redirected; all other source lines are identical. The five route identifiers and order, constant SAT witnesses, implication-path certificates, Horn and renamable-Horn checks, bounded-core limits, independent replay and first-success execution semantics remain unchanged. All 67 previously canonical PNP Python modules were inspected at the exact preceding head; one canonical consumer, six identified legacy consumers and the hypothesis-synthesis tests use canonical router imports. Five active workflow definitions gain canonical source triggers; the unified-portfolio workflow already covers canonical PNP modules. Namespace regression covers shared module and function identity; historical certificate fixtures cover SAT and UNSAT replay and rejection controls. The old path remains a transitional module alias. Other unified-portfolio routing dependencies (triple parity, constraint algebra, compositional search, recursive separators and reduction portfolio) remain legacy modules. Frozen evaluation, formal proof and historical evidence sources are outside the migration scope. Exhaustive repository-wide dependency scanning, runtime verification and independent release acceptance remain outstanding. Release HOLD.

### Triple parity certificate migration

The exact signed triple-block reduction now resides in `remetheon/research/pnp_triple_parity.py`. Its structural-kernel import was redirected to the canonical namespace; all other source lines are identical. The six-clause complementary assignment contract, parity relations, normalized variable mapping, binary assembly, local truth-table replay, nested two-SAT certificate verification, lifted witness checks, signed-family controls and historical `mathos-pnp-triple-parity/1` schema remain unchanged. All 68 previously canonical PNP Python modules were inspected at the exact preceding head; two canonical consumers and one identified legacy consumer use canonical imports. The triple-parity tests gain a historical certificate fixture and namespace tests verify shared module and function identity. Two workflows gain canonical path triggers; the existing unified-portfolio and evidence-audit workflows already cover canonical PNP modules. The former module is a transitional alias. Frozen evaluation, formal proof and historical evidence sources are outside the migration scope. Exhaustive repository-wide dependency scanning, runtime verification and independent release acceptance remain outstanding. Release HOLD.

### Constraint algebra migration

The bounded local Boolean relation algebra now resides in `remetheon/research/pnp_constraint_algebra.py`. Its single structural-kernel import was redirected to the canonical namespace; all other source lines are identical. Bijunctive and affine compilation, exact local truth-table checks, Gaussian elimination and XOR provenance replay, bounded conditioning, two-branch UNSAT requirements, lifted witnesses, resource limits and historical `mathos-pnp-relation-algebra/1` and `mathos-pnp-mixed-algebra/1` schemas remain unchanged. All 69 previously canonical PNP Python modules were inspected at the exact preceding head; one canonical consumer and five identified legacy consumers use canonical imports. Six active workflows gain canonical source triggers; the unified-portfolio workflow already covers canonical PNP modules. The algebra tests gain historical certificate fixtures and namespace tests check shared module, function and exception identity. The former module is a transitional alias. Frozen evaluation, formal proof and historical evidence sources are outside the migration scope. Exhaustive repository-wide dependency scanning, runtime verification and independent release acceptance remain outstanding. Release HOLD.

### Compositional search migration

The certified componentwise strong-backdoor search now resides in `remetheon/research/pnp_compositional.py`. Its structural-kernel import was redirected to the canonical namespace; all other source lines are identical. Variable-disjoint decomposition, deterministic candidate enumeration, full branch coverage, nested algebra verification, unknown/UNSAT/SAT decision semantics, isolated OR obstruction replay, resource bounds and historical `mathos-pnp-compositional/1` and `mathos-pnp-isolated-or-bound/1` schemas remain unchanged. All 70 previously canonical PNP Python modules were inspected at the exact preceding head; one canonical consumer and two identified legacy consumers use canonical imports. Two workflows gain canonical path triggers; the unified-portfolio workflow already covers canonical PNP modules. Historical certificate fixtures and namespace identity regressions were added. The former module is a transitional alias. Frozen evaluation, formal proof and historical evidence sources are outside the migration scope. Exhaustive repository-wide dependency scanning, runtime verification and independent release acceptance remain outstanding. Release HOLD.

### Recursive separator migration

The recursive separator/conditioning engine now resides in `remetheon/research/pnp_recursive_separators.py`. Its structural-kernel import was redirected to the canonical namespace; all other source lines are identical. AND partitioning, OR binary splits, structural separator scoring, algebra leaves, three-valued decision propagation, independent tree replay, resource accounting, exclusive-scope obstruction verification and historical `mathos-pnp-recursive/1` and `mathos-pnp-exclusive-scope/1` schemas remain unchanged. All 71 previously canonical PNP Python modules were inspected at the exact preceding head; one canonical consumer and two identified legacy consumers use canonical imports. Two workflows gain canonical path triggers; the unified-portfolio workflow already covers canonical PNP modules. Historical certificate and namespace identity regressions were added. The former module is a transitional alias. Frozen evaluation, formal proof and historical evidence sources are outside the migration scope. Exhaustive repository-wide dependency scanning, runtime verification and independent release acceptance remain outstanding. Release HOLD.

### Reduction portfolio migration

The restricted CNF preprocessing portfolio now resides in `remetheon/research/pnp_reduction_portfolio.py`. Its structural-kernel import was redirected to the canonical namespace; all other source lines are identical. Unit propagation, pure literal elimination, subsumption, bounded resolution, existential satisfiability preservation, neighbor and clause growth caps, variable mapping, independent trace replay and valid-prefix semantics remain unchanged. All 72 previously canonical PNP Python modules were inspected at the exact preceding head; the unified portfolio and one identified legacy consumer use canonical imports. Three workflows gain canonical path triggers. Historical reduction trace fixtures and namespace identity regressions were added, including all six unified portfolio routing modules. The unified portfolio has no remaining direct legacy imports. The former reduction module is a transitional alias. Frozen evaluation, formal proof and historical evidence sources are outside the migration scope. Exhaustive repository-wide dependency scanning, runtime verification and independent release acceptance remain outstanding. Release HOLD.

### Evidence benchmark dependency consolidation

The recursive and algebra research frontiers now reside in `remetheon/research/pnp_recursive_frontier.py` and `remetheon/research/pnp_algebra_frontier.py`. Each implementation changes only its structural-kernel and outcome-engine imports; all other lines are identical. The benchmark's remaining two direct legacy imports now reference canonical modules, with no changes to case generation, ordering, seeds, quotas, digests, evidence audit, metrics or historical schemas. All 73 previously canonical PNP Python modules were inspected at the exact preceding head; the benchmark, four identified legacy consumers and three existing frontier/consumer tests use canonical imports. Six workflows gain canonical source triggers; the evidence-audit workflow already covers canonical PNP modules. The two frontier workflows invoke canonical CLI entry points and exercise legacy CLI help. Historical structured benchmark fixtures and namespace identity regressions were added. Former paths remain transitional module and CLI aliases. Historical research documentation, frozen evaluation and formal proof files are outside the migration scope. Both the unified portfolio and evidence benchmark have no remaining direct legacy imports. Exhaustive repository-wide dependency scanning, runtime verification and independent release acceptance remain outstanding. Release HOLD.

### External SATLIB verification migration

The strict DIMACS ingress and independent DRUP verifier, reference witnesses and wall-bounded audit frontier now reside in `remetheon/research`. The reference implementation retains its exact Git blob. Engine changes are restricted to dependency imports and resolution of the unchanged manifest at its original path; frontier changes are restricted to dependency imports and canonical worker dispatch. The six identified canonical external consumers and existing SATLIB tests use canonical imports. Seven active workflows gain canonical SATLIB source triggers and preserve legacy data triggers; the SATLIB workflow invokes the canonical CLI and checks both entry points. Former modules are transitional aliases, not duplicate implementations, to preserve unverified and historical callers. The manifest blob is pinned by a regression assertion; schema strings, proof replay rules, resource bounds, frozen historical manifests, evaluation gates and formal proof sources are unchanged. Dependency discovery used a stale default-branch index plus exact merged-head inspection of identified files, not an exhaustive repository scan. Runtime CI and independent release acceptance remain outstanding. Release HOLD.

### Adaptive decision v16 migration

The adaptive decision engine and research frontier now reside in `remetheon/research`. Both relocated implementations change only dependency imports; search, three-valued decisions, quota borrowing, certificate replay, resource accounting, deterministic suite generation and historical schemas are unchanged. Identified research consumers and existing tests use canonical imports. Former paths remain transitional module aliases; the frontier alias also forwards CLI execution. Namespace regressions check module, function and exception identity and the SATLIB integration. Certified learning, proof abstraction and learning-frontier dependencies remain in the legacy namespace until separately migrated. Frozen historical manifests, formal proof sources and frozen evaluation gates are excluded. Dependency discovery used indexed results plus exact-head inspection of identified files; full-tree scanning, runtime validation and independent release acceptance remain outstanding. Release HOLD.

### Certified mathematical learning v14 migration

The certified constraint-learning engine and learning research frontier now reside in `remetheon/research`. Only three engine dependency imports and six frontier dependency imports change; mathematical search, candidate enumeration, lemma verification, independent resolution replay, resource limits, report schema identifiers and evaluation seed remain unchanged. Three identified canonical research consumers and two existing test suites use canonical imports. Namespace tests check shared module, function, exception and adaptive/unified integration identity. Former paths remain thin module aliases, with CLI forwarding for the frontier. Active dependent workflow triggers are extended and the learning workflow invokes the canonical CLI while checking both entry points. Frozen historical manifests, verification gates and formal proof sources are excluded. Dependency discovery used indexed results and exact-head inspection of identified files; exhaustive scanning, runtime verification and independent acceptance remain outstanding. Release HOLD.

### Proof abstraction v15 migration

The proof abstraction engine and research frontier now reside in `remetheon/research`. Only one engine dependency import and five frontier dependency imports change; compression, signed embeddings, certificate verification, resource limits, deterministic evaluation and report schemas remain unchanged. Identified canonical and legacy consumers and existing test suites use canonical imports. Namespace tests check module, function, exception and adaptive/SATLIB integration identity. Former paths remain thin compatibility aliases, including CLI forwarding for the frontier. Active workflow triggers are extended and the abstraction workflow checks both entry points. Frozen historical manifests, verification gates and formal proof sources are excluded. Targeted indexed dependency discovery is not an exhaustive scan; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Mathematical proof library v17 migration

The proof library and v17 research frontier now reside in `remetheon/research`. Only one engine dependency import and four frontier dependency imports change; indexed retrieval, signed matching, RUP replay, reconstruction, resource bounds and evaluation configuration remain unchanged. Identified canonical and legacy consumers and active tests use canonical imports. Namespace regressions check shared module, class, function and exception identity. Former paths remain compatibility aliases, including frontier CLI forwarding. Active workflow triggers and invocations are updated without changing historical frozen verification gates or manifests. Formal proof sources and frozen historical probe are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Knowledge library v16 migration

The verified knowledge library and its research frontier now reside in `remetheon/research`. Only two engine dependency imports and five frontier dependency imports change; template validation, signature indexing, certificate-backed retrieval, premise strengthening, independent replay, resource limits and deterministic evaluation remain unchanged. Six identified research consumers and four existing test suites use canonical imports. Namespace regressions check shared module, function and exception identity. Former paths remain compatibility aliases, including frontier CLI forwarding. Active dependent workflow triggers and invocations are updated without changing historical frozen verification gates or manifests. Formal proof sources and frozen historical evidence are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Certified mathematical analogy v17 migration

The certified analogy engine and its research frontier now reside in `remetheon/research`. Only two engine dependency imports and five frontier dependency imports change; signed structural matching, strengthening witnesses, certificate-backed transfer, verification, resource limits and deterministic evaluation remain unchanged. Three identified research consumers and three existing test suites use canonical imports. Namespace regressions check shared module, function and exception identity. Former paths remain compatibility aliases, including frontier CLI forwarding. Active workflow triggers and invocations are updated without changing frozen historical verification gates or manifests. Formal proof sources and frozen evidence are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Semantic implication transfer v18 migration

The semantic implication engine and its research frontier now reside in `remetheon/research`. Only three engine dependency imports and five frontier dependency imports change; bounded resolution closure, closure replay, certified implication transfer, logical entailment witnesses, resource limits and deterministic evaluation remain unchanged. Three identified research consumers and two existing test suites use canonical imports. Namespace regressions check shared module, function and exception identity. Former paths remain compatibility aliases, including frontier CLI forwarding. Active workflow triggers and invocations are updated without changing frozen historical verification gates or manifests. Formal proof sources and frozen evidence are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Guided multi-wave inference v19 migration

The guided inference engine and research frontier now reside in `remetheon/research`. Only two engine dependency imports and five frontier dependency imports change; bounded multi-wave deduction, closure replay, compact views, independent verification, resource limits and deterministic evaluation remain unchanged. Three identified research consumers and the existing guided inference test suite use canonical imports. Namespace regressions check shared module, function and exception identity. Former paths remain compatibility aliases, including frontier CLI forwarding. Active workflow triggers and invocations are updated without changing frozen historical verification gates or manifests. Formal proof sources and frozen evidence are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Guarded implication paths v17.16 migration

The guarded implication paths engine and research frontier now reside in `remetheon/research`. Only dependency imports change (three engine lines and fifteen frontier lines); guarded deduction, prefix and recipe verification, resource bounds, schema identifiers and deterministic evaluation remain unchanged. Five identified research consumers and two existing test suites use canonical imports. Namespace regressions check shared module, function and exception identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding; not-yet-migrated implication, composite and library extensions remain explicitly imported from the legacy namespace. Active workflow triggers and invocations are updated without changing frozen historical verification gates or manifests. Formal proof sources and frozen evidence are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Guarded library portfolio v17.17 migration

The guarded library portfolio engine and research frontier now reside in `remetheon/research`. Only dependency imports change (2 engine lines and 15 frontier lines); cooperative and sequential proof scheduling, guarded prefix verification, certificate reconstruction, resource bounds, schema identifiers and deterministic evaluation remain unchanged. The existing portfolio test suite uses canonical imports and namespace regressions check shared module, function and exception identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding; not-yet-migrated dependencies remain explicitly imported from the legacy namespace. The active portfolio workflow triggers on canonical paths and invokes the canonical CLI while checking both entry points. Frozen historical gates, manifests and formal proof sources are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Protected reserve adaptive scheduler v17.18 migration

The adaptive budget scheduler and research frontier now reside in `remetheon/research`. Only dependency imports change (2 engine lines and 15 frontier lines); protected reserves, cooperative resource allocation, bounded exploration, scheduling policies, independent certificate verification, historical schemas and deterministic evaluation remain unchanged. Two identified research consumers and two existing test suites use canonical imports. Namespace regressions check shared module, function and exception identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding; not-yet-migrated dependencies remain explicitly imported from the legacy namespace. Active scheduler and learned gate workflows trigger on canonical paths and invoke the canonical CLI; both entry points are checked in the scheduler workflow. Frozen historical gates, manifests and formal proof sources are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Evidence-trained fallback gate v17.19 migration

The learned gate engine and research frontier now reside in `remetheon/research`. The engine is byte-identical and only 15 frontier dependency import lines change; training and discovery thresholds, learned bucket rules, held-out evaluation, protected reserve scheduling and independent certificate verification remain unchanged. The existing learned gate test suite uses canonical imports and namespace regressions check shared module, function and class identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding; not-yet-migrated dependencies remain explicitly imported from the legacy namespace. The active gate workflow triggers on canonical paths and invokes the canonical CLI while checking both entry points. Frozen historical gates, manifests and formal proof sources are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Adaptive proof reuse v17.2 migration

The adaptive library retrieval engine and research frontier now reside in `remetheon/research`. Only dependency imports change (1 engine lines and 4 frontier lines); adaptive structural matching, certificate-backed retrieval, proof reconstruction, resource bounds and deterministic evaluation remain unchanged. The existing adaptive retrieval test suite uses canonical imports and namespace regressions check shared module, function and class identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding; the not-yet-migrated ablation dependency remains explicitly imported from the legacy namespace. The active adaptive retrieval workflow triggers on canonical paths and invokes the canonical CLI while checking both entry points. Frozen historical gates, manifests and formal proof sources are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Offline knowledge admission v17.7 migration

The mathematical library admission engine and research frontier now reside in `remetheon/research`. Only dependency imports change (3 engine lines and 6 frontier lines); certified fragment admission, independent replay, library snapshots, bounded expansion and deterministic evaluation remain unchanged. Eleven identified research consumers (four canonical and seven legacy) and the existing admission test suite use canonical imports. Namespace regressions check shared module, function and class identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding; not-yet-migrated dependencies remain explicitly imported from the legacy namespace. Active dependent workflow triggers and admission CLI invocations are updated without changing frozen historical verification gates or manifests. Formal proof sources and frozen evidence are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Signed orbit compaction v17.11 migration

The mathematical library canonicalization engine and research frontier now reside in `remetheon/research`. Only dependency imports change (1 engine lines and 7 frontier lines); signed structural equivalence, canonical representations, witness verification, certificate integrity, compaction bounds and deterministic evaluation remain unchanged. Ten identified research consumers (four canonical and six legacy) and the existing canonicalization test suite use canonical imports. Namespace regressions check shared module and function identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding; not-yet-migrated dependencies remain explicitly imported from the legacy namespace. Active dependent workflow triggers and canonicalization CLI invocations are updated without changing frozen historical verification gates or manifests. Formal proof sources and frozen evidence are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Orbit-disjoint proof transfer v17.12 migration

The structural orbit classification engine and research frontier now reside in `remetheon/research`. Only dependency imports change (2 engine lines and 10 frontier lines); signed equivalence, orbit registry classification, disjoint evaluation selection, certificate integrity and deterministic evaluation remain unchanged. Seven identified research consumers (four canonical and three legacy) and the existing orbit split test suite use canonical imports. Namespace regressions check shared module, class and function identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding; not-yet-migrated dependencies remain explicitly imported from the legacy namespace. Active dependent workflow triggers and orbit frontier CLI invocations are updated without changing frozen historical verification gates or manifests. Formal proof sources and frozen evidence are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Signed incidence retrieval v17.10 migration

The signed incidence retrieval engine and research frontier now reside in `remetheon/research`. Only dependency imports change (1 engine lines and 7 frontier lines); signed incidence indexing, structural matching, certificate reconstruction, independent verification, pair enumeration bounds and deterministic evaluation remain unchanged. The existing incidence retrieval test suite uses canonical imports and namespace regressions check shared module, function and class identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding; not-yet-migrated dependencies remain explicitly imported from the legacy namespace. The active incidence workflow triggers on canonical paths and invokes the canonical CLI while checking both entry points. Frozen historical gates, manifests and formal proof sources are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Failure-directed resolution cones v17.13 migration

The mathematical failure cone engine and research frontier now reside in `remetheon/research`. Only dependency imports change (3 engine lines and 7 frontier lines); resolution cone discovery, failure-directed candidate pools, matched snapshots, certificate reconstruction, independent replay, resource bounds and deterministic evaluation remain unchanged. The existing failure cone test suite uses canonical imports and namespace regressions check shared module, function and class identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding; not-yet-migrated dependencies remain explicitly imported from the legacy namespace. The active failure cone workflow triggers on canonical paths and invokes the canonical CLI while checking both entry points. Frozen historical gates, manifests and formal proof sources are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Hierarchical guarded lemma macros v17.15 migration

The mathematical lemma macro engine and research frontier now reside in `remetheon/research`. Only dependency imports change (2 engine lines and 10 frontier lines); guarded lemma composition, signed alignments, certificate verification, hierarchical construction, resource bounds and deterministic evaluation remain unchanged. The existing lemma macro test suite uses canonical imports and namespace regressions check shared module, function and class identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding; not-yet-migrated dependencies remain explicitly imported from the legacy namespace. The active lemma macro workflow triggers on canonical paths and invokes the canonical CLI while checking both entry points. Frozen historical gates, manifests and formal proof sources are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Counterexample guard refinement v17.14 migration

The mathematical guard refinement engine and research frontier now reside in `remetheon/research`. Only dependency imports change (3 engine lines and 9 frontier lines); counterexample-guided refinement, guarded entailment repair, certificate verification, independent replay, resource bounds and deterministic evaluation remain unchanged. Five identified canonical research consumers and the existing guard refinement test suite use canonical imports. Namespace regressions check shared module, function and class identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding; not-yet-migrated dependencies remain explicitly imported from the legacy namespace. Active dependent workflow triggers and guard refinement CLI invocations are updated without changing frozen historical verification gates or manifests. Formal proof sources and frozen evidence are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Memoized proof retrieval v17.9 migration

The memoized mathematical proof retrieval engine and research frontier now reside in `remetheon/research`. Only dependency imports change (1 engine lines and 7 frontier lines); cache semantics, signed matching, certificate reconstruction, independent replay, resource accounting and deterministic evaluation remain unchanged. The identified orbit-disjoint research consumer and existing memoized retrieval test suite use canonical imports. Namespace regressions check shared module, function and class identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding; not-yet-migrated dependencies remain explicitly imported from the legacy namespace. Active memoized retrieval, orbit-disjoint and failure-cone workflow triggers are updated, and the memo frontier workflow invokes the canonical CLI while checking both entry points. Frozen historical gates, manifests and formal proof sources are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Proof library v17 ablation migration

The proof library ablation engine, independent replay verifier and reference oracle now reside in `remetheon/research/pnp_library_ablation.py`. Only two dependency import lines change; replay, oracle, comparative evaluation, resource limits and experimental controls remain unchanged. Identified research consumers and existing test suites use canonical imports. Namespace regressions check shared module, function and class identity. The legacy path remains a compatibility alias including CLI forwarding. Active dependent workflow triggers and ablation CLI invocations are updated without changing frozen historical verification gates or manifests. Formal proof sources and frozen evidence are excluded. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Parameterized proof paths v17.3 migration

The parameterized implication path engine and research frontier now reside in `remetheon/research`. Only dependency imports change (1 engine line and 3 frontier lines); implication graph construction, signed path certificates, bounded traversal, independent replay and deterministic evaluation remain unchanged. Sixteen identified research consumers (thirteen canonical and three legacy) and two existing test suites use canonical imports, including function-local imports. Namespace regressions check shared module, class and function identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding. Active dependent workflow triggers and frontier CLI invocations are updated without changing frozen historical verification gates, manifests or formal proof sources. Historical research documentation remains valid through compatibility forwarding. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Signed Horn proof schemas v17.4 migration

The signed Horn proof schema engine and research frontier now reside in `remetheon/research`. Only dependency imports change (1 engine line and 3 frontier lines); signed polarity selection, Horn propagation, trace certificates, independent replay, resource bounds and deterministic evaluation remain unchanged. Thirteen identified research consumers (twelve canonical and one legacy) and the existing signed Horn test suite use canonical imports, including function-local imports. Namespace regressions check shared module, class and function identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding. Active dependent workflow triggers and frontier CLI invocations are updated without changing frozen historical verification gates, manifests or formal proof sources. Dependency discovery is targeted, not exhaustive; runtime verification, Lean verification and independent acceptance remain outstanding. Release HOLD.

### Composite proof schemas v17.5 migration

The composite mathematical proof schema engine and research frontier now reside in `remetheon/research`. Only dependency imports change (1 engine line and 3 frontier lines); unit propagation, prefix verification, residual reductions, implication path integration, composite certificate verification, independent replay, resource bounds and deterministic evaluation remain unchanged. Thirteen identified research consumers (eleven canonical and two legacy) and the existing composite proof test suite use canonical imports. Namespace regressions check shared module, class and function identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding. Active dependent workflow triggers and frontier CLI invocations are updated without changing frozen historical verification gates, manifests or formal proof sources. Dependency discovery is targeted, not exhaustive; runtime verification, Lean verification and independent acceptance remain outstanding. Release HOLD.

### Unified proof schema portfolio v17.6 migration

The unified proof schema portfolio engine and research frontier now reside in `remetheon/research`. Only dependency imports change (1 engine line and 3 frontier lines); strategy dispatch, checked prefixes, certificate verification, cooperative handoff, resource bounds, independent replay and deterministic evaluation remain unchanged. Thirteen identified canonical research consumers and two existing test suites use canonical imports. Namespace regressions check shared module, class and function identity. Legacy paths remain compatibility aliases, including frontier CLI forwarding. Active dependent workflow triggers and frontier CLI invocations are updated without changing frozen historical verification gates, manifests or formal proof sources. Dependency discovery is targeted, not exhaustive; runtime verification and independent acceptance remain outstanding. Release HOLD.

### Consolidated PNP namespace dependency audit

At reviewed head `efd6ff2`, the complete Git tree inventory showed 92 immediate canonical research Python files at the PR base, 146 at the reviewed head, and 353 legacy-only immediate research Python files. All 54 newly canonical implementations retain their matching legacy compatibility path. Exact Git blob comparison against the expected alias templates confirmed 27 module-only and 27 module-plus-CLI forwarding aliases. Targeted source inspection of all 54 found no direct legacy research imports; historical schema identifiers and the SATLIB data manifest location remain unchanged. The new scoped AST audit checks explicit imports (including package-form and function-local imports), canonical target existence, scoped static cycles and exact aliases, reports the broader canonical PNP graph separately, and optionally checks module identity in fresh interpreters in both import orders and all 54 canonical/legacy CLI help invocations. Static audit and runtime checks are wired into a separate CI workflow; these new checks are not represented as already passing. Dynamic import resolution and full-repository dependency analysis are not certified by this scoped gate. No legacy paths removed. Independent mathematical acceptance remains outstanding. Release HOLD.

### Migration planner compatibility audit correction

The native workspace review at `96861af` passed its research namespace and retained evidence contract (55 tests), browser job, and existing migration planner unit tests, but its repository-wide read-only inventory failed with `Destination collision: remetheon/research/pnp_abstraction_frontier.py`. The planner's explicit research bridge allowlist covered only 16 earlier aliases. Add all 54 newly reviewed names from the scoped namespace audit, bringing the explicit allowlist to 70 research modules. Retain exact forwarding-body checks, tracked destination and symlink protections, manual-review dispositions, and fail-closed handling of unrecognized or modified bridges. Add fixture tests for all 54 aliases and rejection of altered or unknown bridges. No mathematical source, evidence, workflow gate or compatibility alias is changed. Full inventory and new regression execution remain pending at the new head. Release HOLD.

### Residual identity audit and frozen evidence path correction

Artifact `identity-migration-review` (run 47113610898, artifact 15722858205, head `299ae35`) was inspected. Archive SHA-256 `e43b390c3c2fb1ce0c207f57925524aca4f3f55d01542296db52f1ea30f4f857` matched the published digest; inventory body digest `1529663367ad8cc8c1a4e65cad0ee5fe56697d18336b53f33e2d69ac586b956a` recomputed correctly and the applied-plan record matched. The 133 manual-review entries comprise 70 research aliases, 7 core aliases, 1 research initializer, 40 document layout/provenance records, 10 historical evidence records and 5 digest/signature-bearing records. All 78 residual filenames are compatibility paths; the 18 residual text paths comprise 15 evidence/digest records and 3 core compatibility files. None is approved for removal. The isolated candidate's 1,611 proposed changes included frozen evaluation manifests, the independent frozen probe and workflow, so the candidate is not safe to apply wholesale. Explicitly protect the eight SATLIB/frozen JSON datasets, historical frozen workflow and independent frozen probe in the planner; fixture regression checks retention of all ten paths and bytes. This does not certify other historical schemas or all proposed changes.

At `299ae35` the dedicated namespace dependency audit, native workspace, brand consistency and identity migration candidate workflows passed; six external PNP workflows failed with the same missing retained coloring heldout dataset. Six external research consumers now resolve their heldout JSON via the existing corpus.MANIFEST directory rather than the relocated module's __file__. A regression checks all six chained manifest extensions against the retained files. No dataset, frozen workflow, frozen probe, solver algorithm or acceptance threshold changes. New-head CI remains required; the isolated rename candidate remains unapproved. Release HOLD.

### Legacy structural kernel consumer migration

At `33630f7`, the read-only consumer inventory identified 97 relative import references in 45 legacy-only research Python files. This batch redirects the 40 structural kernel imports to `remetheon.research.pnp_structural_kernel`, preserving imported symbols, all other source lines, legacy file locations and compatibility aliases. Adds a static regression covering the exact 40 migrated consumers. No solver algorithms, proof sources, frozen evidence, historical workflow or thresholds are intentionally changed. Regenerated inventory and new-head CI required. The other 57 relative references, dynamic import signals and external callers remain under review. No alias retirement authorized. Release HOLD.

### Legacy outcome engine consumer migration

The completed consumer inventory at `3395d1a` (run 47126035694, artifact 15734065409, archive SHA-256 `1c11566d2f7fe00597e8b3387ee8c67a12083efc05ff9dac7c21b21e76a757a8`) confirms 353/353 legacy-only Python files scanned, zero remaining structural kernel findings in that scope and 57 remaining relative import references. This batch redirects all 23 observed outcome engine references to `remetheon.research.pnp_outcome_engine`, preserving the imported `checkpoint` symbol, file locations and compatibility aliases. Adds a static regression for those 23 consumers. Remaining 34 relative references are expected in unified portfolio and evidence groups; new-head inventory and runtime CI required. No alias retirement or full-tree rename authorized. Release HOLD.

### Legacy unified portfolio consumer migration

The downloaded consumer inventory at `ea90c6f` (run 47127367083, artifact 15734510809, independently checked SHA-256 `b1bea0d55fa380dee14036778e35c120674c969f0496aa55127da12518ba2095`) confirms 1,379/1,379 tracked Python files and 353/353 legacy-only research files scanned without errors, zero structural kernel or outcome engine findings in the legacy-only scope, and 34 remaining relative import references. This batch redirects 17 unified portfolio imports in 16 legacy research files, including a function-local `Slice` import, to the canonical implementation. All imported names and aliases remain unchanged. Adds a static regression for exact consumer and symbol coverage. Expected remaining relative references: 15 evidence benchmark, one evidence scheduler and one failure synthesis. New-head inventory and runtime CI required. No alias retirement or full-tree rename authorized. Release HOLD.

### Legacy evidence consumer migration

The independently digest-checked inventory at `ea90c6f` (artifact 15734510809) identifies 17 evidence-related relative imports across 15 legacy-only research files. After the unified portfolio import-only batch `d1cee2a`, each of these 17 source locations was re-read at the exact head, matched to its tracked blob metadata and confirmed outside the protected frozen evidence paths. This batch redirects 15 evidence benchmark imports, one evidence scheduler import and one failure synthesis import to their canonical implementations, retaining all imported symbols and aliases. Adds a static regression covering all 17 sites. The original 97 identified relative import sites have now been migrated by source inspection; a regenerated inventory must confirm the expected zero residual findings in that scope. At preparation time the preceding unified portfolio inventory workflow was still queued. Broader absolute imports, dynamic import signals, historical references and external callers remain under review. No alias retirement or full-tree rename authorized. Release HOLD.
