# Production distribution contract — proposed review scope

Reviewed main: cd250246d027faf1d8b348bb0109c0d3fc43ac9b. No root build metadata, approved package-index name, dependency lock or supported distribution contract exists. Both principal package initializers report 0.1.0; the historical research release note identifies an unpublished release candidate, not a Python package release authorization. Root Apache-2.0 LICENSE is present. No change to root metadata, historical version, existing requirements, or publication settings is proposed here.

## Proposed boundaries and decisions

| Item | Observed evidence or proposed acceptance |
| --- | --- |
| Core roots | remetheon: 302 tracked files; legacy root: 441. Preserve aliases and all 22 existing data assets. |
| Separate remetheonx | Four files, two Python and two JSON. Included in rehearsal only to evaluate combined payload; maintainers must decide production ownership and whether separately distributed. |
| Total candidate payload | 747 tracked files: 723 Python, 24 assets/resources. |
| Build backend | Rehearse standard setuptools 80.9.0 and wheel 0.45.1; these are test pins, not an approved full build dependency lock. |
| Python support | Existing docs specify 3.11 or later; test only 3.11 on Linux. No wider platform guarantee. |
| Dependencies | Existing root requirements pin openai==2.51.0 directly; research ranges torch>=2.2,<3 and transformers>=4.40,<5. Neither provides a complete dependency lock. Optional OCR needs Pillow plus system Tesseract; frozen external evaluation pins python-sat==1.8.dev24. |
| Runtime inventory | Enumerate absolute non-stdlib imports and source locations; distinguish other checkout roots. Dynamic imports, optional branches, external executables, data paths, import-name/distribution mapping and transitive requirements need review. |
| License | Copy the exact root LICENSE into both probe archives. Verify third-party notices, resource rights and distribution-specific obligations before approval. |
| Public metadata | Distribution name availability/ownership, release version, dependency extras, console-script names, platform support and support lifecycle remain decisions. |
| External resources | Preserve the eight legacy manifests, canonical UI files and templates; SATLIB corpus and pinned repair checkout remain external inputs, not bundled corpora. |

## Standard-backend experiment

Stage the three tracked package roots outside the checkout, plus LICENSE and generated probe-only pyproject.toml and README. Explicitly enumerate packages and exact data-file names (no broad repository glob). Use the ordinary setuptools PEP 517 backend to build a wheel and source distribution, validate byte-for-byte package payloads in both, rebuild a wheel from the safely unpacked source distribution, then install that wheel offline in a fresh virtual environment. Confirm installed payload bytes, resource loading, a representative compatibility import and exact local linear-equation verification. Check three provisional console scripts exist and compare the two benchmark help outputs; do not launch a server or invoke a paid/remote service.

The temporary name remetheon-distribution-contract-probe and version 0.0.0 are not proposed public names or versions. Empty dependency metadata isolates the tested local paths; it does not claim that all modules are dependency-free. The wheel and sdist are discarded after the experiment; only hash reports, the generated configuration and a static import inventory are retained. Direct and rebuilt archives need not be byte-identical because timestamps and metadata can vary; exact package payload equality is required. No registry upload or release action exists in this workflow.

Three new unit tests cover metadata/data layout, rejection of unowned Python files and import classification. Full repository build and installation are CI targets, not results until the run completes. The existing 70-bridge identity, CLI and serialization rehearsals remain unchanged; this test addresses standard build backend behavior, not replacing those checks.

## Production acceptance blockers

Approve distribution scope, name, version and licensing/notice review; reconcile external imports with explicit dependency/extra mappings and a repeatable locked build; run isolated installation tests for approved feature sets, operating systems and Python versions; audit public entrypoints, resource paths and dependency/security policy; obtain independent release acceptance under existing governance. Permanent mathematical evidence storage and read-only retrieval still require an owner. Review-only PR #705 and #706 are independent follow-ups; neither this probe nor their passing tests approve release or alias retirement.

Production release HOLD.
