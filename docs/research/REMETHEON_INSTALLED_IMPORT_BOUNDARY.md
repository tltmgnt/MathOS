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
