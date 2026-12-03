# Installed import and resource boundary — diagnostic profile

Base 1e05f9496dd75606f1e126b1fd41301c7b139fda is merged PR #707. All 15 final PR-head workflows succeeded. Its final distribution artifact 15750878838 from [run 47157252586](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47157252586) was downloaded and verified: ZIP SHA-256 fa4f22a5792d61aaeb53cdcd828a45c1519fd517f24a6fcf2a374718fe04c144, CRC and all five internal hashes passed with complete manifest coverage. Report subject 71386286b904ad93b8a86ece8674947b611299ca. It reports 747 matching files at every packaging stage, three provisional scripts, one help pair, verified local equation, and nine dependency groups. The final source-pinned dependency test passed in CI. No formal PR review submissions were returned for #707. Merge is not release acceptance.

## Proposed scope

Use the existing non-release standard wheel builder with exact tracked payload checks, source-pinned dependency ledger verification and offline no-dependency installation. Launch a fresh isolated Python interpreter for each tracked Python module (expected 723, including ten package initializers and the two guarded __main__ modules imported by dotted name, never executed as scripts). Record successes, missing imports, timeouts, other errors and blocked operations individually. Classify a missing import by its reported top-level name using the existing ledger, without treating that mapping as proof of causal completeness. Never silently remove a module from the inventory.

Workers run outside checkout, without inherited credentials or PYTHONPATH, with bytecode writes disabled, Linux CPU/address-space/file-size/descriptor limits and an eight-second parent timeout. Audit hooks block attempted Python-level network, process creation, dynamic native-library loading, file mutations and reads outside the designated runtime paths. This is an accidental-side-effect guard for reviewed repository code, not a security sandbox or general network isolation guarantee. No server, model service, solver benchmark or external process is intentionally launched. Use only on reviewed source, disposable Linux CI and scoped read-only credentials.

## Finite candidate feature matrix

| Feature | Proposed check | Not established |
| --- | --- | --- |
| Native workspace / equation solver | Required import set; exact 2x+5=13 verification | Browser acceptance, full math coverage, accessibility |
| Retained CLI namespace | Both evidence benchmark module imports | All runtime invocations (prior equivalence remains separate) |
| Packaged resources | All 24 file hashes using importlib.resources; parse all ten JSON resources | Every dynamic resource consumer |
| External SAT manifests | Seven canonical loader calls in isolated install | Corpus access, reference solver execution |
| Optional AI/OCR | Adapter modules import without feature dependencies; verify all nine reviewed top-level dependency names absent | Remote AI calls, OCR system executable or image processing |
| REMETHEON X | Root import, JSON resource bytes | Autonomous research behavior |
| Checkout-only and research paths | Every import observed and classified | Supported standalone imports or approved extras |

Sixteen named module imports and the resource profile are required to pass; all other imports are diagnostic, including known missing checkout or optional research dependencies. No failed diagnostic import counts as supported. The artifact retains all individual outcomes, resource results, source payload hashes and manifest. The first execution establishes evidence, not an approved public API list. An unresolved diagnostic must be investigated before distribution acceptance. The wheel is discarded, not published. No production metadata or research code changes; all aliases preserved. Future changes to reviewed import sites require renewed review. Production release HOLD.

## First installed-boundary results — verified 2026-12-03

[Run 47159351834](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47159351834), job 144442162792, passed at exact subject 669dd037bd88131c6f2456bd50d40310ed1868d7, tree 2c4c645fe48d0453b427204620f5b964a7e9236c. Downloaded artifact 15751394352, 52,075 bytes, ZIP SHA-256 978946e74ea3ab94c8bce1033744a687cf35eff8eee9da3542064053509aa341 matched metadata. CRC and all three inner hashes verified with exact manifest coverage. Recomputed 723 unique module/source rows, exact correspondence to all Python paths in the 747-entry payload ledger, 709 imported, 13 missing checkout-only imports and one missing research import. Every imported origin names a tracked payload path. All blocked-event lists are empty. All 16 required imports, 24 resource hashes, seven manifest loader calls and finite workspace equation passed; all nine dependency names were absent. All 747 payload SHA-256 values match the preceding distribution artifact 15750878838. The wheel itself was not retained; its reported digest is a CI observation.

| Package root | Imported | Missing |
| --- | ---: | ---: |
| Canonical | 287 | 1 |
| Compatibility | 420 | 13 |
| Separate REMETHEON X | 2 | 0 |
| Total | 709 | 14 |

Of the 14 missing modules, eleven report scripts, two models and one numpy. Seven research modules have direct imports of scripts; four additional modules (tga_proctor, tga_proctor_advanced, tga_proctor_scope_gap, tga_proctor_unified) depend on tga_agent or its dependent proctors, whose import needs scripts.millennium_docx. The legacy web alias imports canonical web, which needs models. The numerical Zeta TDA experiment imports NumPy and SciPy at top level; the observed failure is NumPy, the first missing import, not a successful SciPy check. No additional dependency distribution is approved. Source review of the five indirect cases confirms these paths. The exact exception list and source SHA-256 values are in [the installed import review](../../evidence/distribution/installed-import-review.json).

### Regression and supported-feature boundary

The original diagnostic intentionally required only the narrow profile. Add a separate exact snapshot gate: compare the full ordered 723-row result hash, full payload ledger hash, reviewed exception set, each exception source hash, counts and absence of blocked operations. Changes in any of these, including improvements, require explicit re-review; retain diagnostics and fail instead of silently approving drift. The snapshot is deliberately tied to the reviewed no-dependency Linux/Python 3.11 profile, not portable across every environment. This is a strict source-bound regression, not a blanket approval of the 709 importable modules. Regression tests now exercise altered origins, missing/changed modules, blocked events, changed dependency names and payload changes. New CI must complete before the snapshot gate is considered verified.

For proposed standalone scope, the finite equation-solving path, its required imports, manifest loaders and packaged resource bytes have direct evidence. Browser, OCR, remote AI, external SAT searches, Zeta TDA, Z3 producers and autonomous research are not supported merely by import success; optional environments and explicit resource tests are needed. The older web interface (both names) and eleven research/proctor modules remain checkout-only under this payload. Do not remove those files or retire aliases merely to make the import count green. Next: classify explicit feature-call and resource contracts; consider small offline tests for optional extras and checkout-only resource requirements before production metadata decisions. No existing engine, alias or package payload bytes changed. Production release HOLD.
