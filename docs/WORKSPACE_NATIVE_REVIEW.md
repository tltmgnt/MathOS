# REMETHEON AI native workspace review

This branch stages the deterministic workspace candidate as ordinary application code, separately from ATGA-R orchestration PR #700. The first feature commit changes exactly four application files; subsequent commits add tests and review documentation. It is a draft review, not a release or an accepted interface gate.

## Local preview

From a reviewed checkout, run:

```sh
python -m mathos.workspace
```

Open http://127.0.0.1:8001/ in a browser. The loopback server supports the existing deterministic linear-equation solver, exposes its verification status, and keeps the most recent ten successful interactions in page memory. Refresh or clear the page to remove the visible session history. It does not provide user accounts, cross-device sync, arbitrary symbolic mathematics, or a general AI tutor.

## Review checks

```sh
python -m unittest discover -s tests -p test_workspace_native.py -v
node --check mathos/workspace_assets/workspace.js
```

The separate browser check requires Playwright 1.57.0 and its Chromium browser, a disposable reviewed Linux environment, a nonroot user, and an enabled browser sandbox:

```sh
PYTHONPATH=. python tests/workspace_browser_checks.py
```

The checks cover native solver results, unsupported input, HTTP boundaries and headers, keyboard controls, responsive layout, in-memory history separation, stale result handling and interaction timing. Timing samples are observations, not production service-level guarantees.

## Integration boundary

Do not merge this branch before reconciling PR #700's pre-feature synthesis baseline assumptions. This branch is deliberately separate so the orchestration benchmark can still reproduce its original candidate. The application branch has its own direct native tests rather than relying on template synthesis. Both PRs require review and successful CI; no acceptance receipt has been issued, no external review has been completed, and release remains HOLD. Neither the draft nor passing automated tests constitute independent security, accessibility, or production acceptance.

## Editable mathematical notation

The workspace now includes a local text-based equation editor with insertion
buttons and a live structured MathML preview. It is not a direct manipulation
or WYSIWYG MathML editor. No remote fonts, scripts or rendering services
are required.

| Input | Preview |
| --- | --- |
| (x+1)/(2x) | Structured fraction |
| x^2 or x^(a+b) | Superscript |
| sqrt(x+1) or √(x+1) | Square root |
| [1,2;3,4] | Two-by-two matrix |
| π, θ, α, β, γ, λ, μ, σ, φ, ω | Greek symbols |

Use explicit parentheses when grouping is important. Powers associate to
the right; unary signs bind below powers; multiplication (including
implicit multiplication) and division share left-associative precedence.
Thus 1/2x denotes (1/2)*x, and 1/(2x) denotes a different expression.
Matrix rows are separated by semicolons, columns by commas; matrices must
be rectangular and no larger than 6 by 6. Input is limited to 512 characters,
256 tokens and 24 nested grammar levels. The parser constructs a bounded
expression tree; a fully parenthesized serialization supports semantic
round-trip testing. MathML is generated with DOM element and text APIs,
not inserted as raw markup.

The native solver still supports only the existing ASCII integer-coefficient
linear equation syntax. Valid notation outside that scope is explicitly
preview-only; the UI does not send it to the solver or claim verification.
The server continues to reject unsupported input independently. Editing
the source resets the visible result and invalidates pending responses.
The editor retains no new persistent data.

Run the direct native tests and notation tests:

```sh
python -m unittest discover -s tests -p test_workspace_native.py -v
node --test tests/test_workspace_notation.cjs
node --check mathos/workspace_assets/notation.js
node --check mathos/workspace_assets/workspace.js
```

The browser suite adds an editable-notation scenario for structured
rendering, selection-based insertion, invalid input, preview-only
submission, native solver regression and clearing. CI now requires
seven native Python tests, five JavaScript notation tests and eight
browser scenarios, plus twelve interaction timing samples. These are
required counts, not evidence of passed CI. The notation gate remains
open pending actual browser validation, accessibility evaluation,
solver coverage review and independent acceptance. Release HOLD.

## Local printed equation recognition

The capture panel accepts PNG and JPEG files up to 2 MiB, with a 4 million
pixel and 3000-pixel-per-axis limit. It uses optional local Pillow and
Tesseract dependencies (English printed single-line mode). It does not
call an external recognition service, does not persist uploads in the
application, and uses a temporary re-encoded grayscale image during
recognition. OS-level temporary storage and subprocess isolation still
require independent security review. Install trusted Pillow and system
Tesseract separately. Without those dependencies, the existing typed
workspace still works. Handwriting, spatial mathematical OCR, camera
permission handling and reliable fraction recognition are not implemented.
Recognition is unverified; correct the text and explicitly confirm
insertion, then separately submit the equation. No automatic solution.

Repository identity migration is separate: run the read-only
tools/brand_migration.py against a clean checkout to inventory proposed
renames and protected records. Review and regenerate evidence rather than
silently rewriting authenticated research history.
