# REMETHEON AI native workspace review

This branch stages the deterministic workspace candidate as ordinary application code, separately from ATGA-R orchestration PR #700. The first feature commit changes exactly four application files; subsequent commits add tests and review documentation. It is a draft review, not a release or an accepted interface gate.

## Local preview

From a reviewed checkout, run:

```sh
python -m remetheon.workspace
```

Open http://127.0.0.1:8001/ in a browser. The loopback server supports the existing deterministic linear-equation solver, exposes its verification status, and keeps the most recent ten successful interactions in page memory. Refresh or clear the page to remove the visible session history. It does not provide user accounts, cross-device sync, arbitrary symbolic mathematics, or a general AI tutor.

## Review checks

```sh
python -m unittest discover -s tests -p test_workspace_native.py -v
node --check remetheon/workspace_assets/workspace.js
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
node --check remetheon/workspace_assets/notation.js
node --check remetheon/workspace_assets/workspace.js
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

## Repository identity migration procedure

The public identity is REMETHEON AI and the canonical GitHub repository is
tltmgnt/REMETHEON-AI. The legacy package imports and filenames still need
a coordinated migration; this draft does not claim they are removed.

From a clean checkout, generate a read-only inventory outside the tree:

```sh
python tools/brand_migration.py . > /tmp/rebrand-inventory.json
```

The inventory identifies case-insensitive old-name occurrences, proposed
destination paths, original and revised content SHA-256 values, and manual
review entries. The CI workflow uploads this report as rebrand-inventory.
The planner uses Remetheon for mixed-case code identifiers, remetheon for
lowercase namespaces and REMETHEON for uppercase identifiers. Public
branding remains REMETHEON AI. The public repository URL is mapped
separately. Word documents, protected legal notices and authenticated or
historical records require explicit review; a generic replacement cannot
re-sign evidence or establish its provenance.

On a disposable named review branch, review the exact inventory digest,
then use --apply --approve-sha256 REVIEWED_DIGEST. By default the command
refuses application when manual review items remain; a separately reviewed
partial migration requires --allow-reviewed-residuals. Application is
a local, non-atomic working-tree operation, not a commit or push. Do not
run it in a production checkout. Review the resulting diff, resolve
protected residuals and validate imports, workflows, external contracts,
schemas, reference paths and signed evidence before committing. Preserve
Git history and do not rewrite legal attribution. A full residual audit
and compatibility run are required before declaring the rename complete.

The new capture tests use simulated OCR output to exercise the user
confirmation contract; actual recognition accuracy and the native engine
integration remain to be measured. CI requires nine browser scenarios,
three OCR contract tests and four migration planner tests in addition to
the existing native Python and notation suites. Release remains HOLD.

## Interactive mathematical scratchpad

A fixed 960 by 540 pixel drawing surface supports mouse, touch or pen,
three ink colors and three widths, bounded undo/redo, and region selection.
Images are decoded into page memory and scaled to fit the surface. The
client checks dimensions after decoding; this is not a predecode resource
isolation guarantee. Region selection supports pointer and numeric controls.
Selecting a region stages only a PNG crop in the OCR panel, without a network
request. The user must separately choose local recognition, correct the
unverified result, confirm insertion, and separately solve it. Freehand
handwriting recognition is not supported. Clear or reload discards the
scratchpad. No drawing persistence or full keyboard drawing is provided.
Five model tests and one browser scenario cover the scratchpad. Actual
browser and OCR results remain subject to CI and independent review.

## Optional voice interaction

The workspace offers opt-in browser speech recognition with an explicit
session consent checkbox, a start/stop control and a 15-second listening
limit. Browser speech services may process audio remotely; the application
does not guarantee offline recognition or control provider retention.
No application audio recording, server audio endpoint, or automatic solve
is introduced. Supported English spoken integer/operator tokens are
normalized conservatively; unknown phrases and adjacent number words
remain unchanged for correction. Transcript insertion requires separate
confirmation. Clearing, revoking consent or hiding the page aborts
recognition and invalidates pending callbacks. Typed notation is always
available. Readback uses a browser voice explicitly marked local and
reads the displayed answer and verification status; if no eligible voice
exists, the text result remains available. Browser voice labels are not
independent proof of local execution. No general natural-language math
interpretation or speech accessibility certification is claimed.

Five voice logic tests and one browser scenario with mocked speech APIs
cover normalization, consent, confirmation, readback and stale callbacks.
The combined draft now requires fifteen JavaScript tests (notation,
canvas and voice), eleven browser scenarios, twelve timing samples,
seven native HTTP tests, three OCR contract tests and four migration
planner tests. Actual browser and microphone behavior and real OCR
accuracy remain unconfirmed. The repository-wide migration inventory
has not yet been generated by CI. The namespace rename remains pending.
Release HOLD.

## Contextual mathematical tutor

The local stateless tutor accepts the current supported linear equation
and one explicit action: hint, derive, alternative, check-answer or why.
Three progressive hints reveal guidance in stages; early hints contain
no final answer or complete derivation. The two methods subtract the
constant before dividing, or divide all terms before subtracting.
Zero-coefficient equations use constant comparison instead of division.
Answer checking uses exact rational substitution (equivalent fractions
are accepted), or exact solution-set classification for zero coefficient.
Four predefined follow-up topics explain subtraction, division,
substitution and zero coefficients. This is not a free-form conversational
model or general symbolic solver. Integer coefficients are bounded to
absolute value 10^12 for tutor requests.

Derivation and alternative responses check their final answer against the
existing native solver and return scoped substitution or classification
evidence. No separate proof of every displayed transformation is claimed.
The tutor uses the same loopback Host/Origin, request-size, content-type
and no-store controls as the workspace API. Editing the equation or
clearing the workspace cancels and invalidates pending tutor responses.
No learner account, persistent conversation, model invocation or automatic
solver submission is introduced.

Six additional Python tutor tests, an eighth native HTTP test and a
twelfth browser scenario cover the tutor. Fifteen JavaScript tests,
three OCR contract tests, four migration planner tests and twelve timing
trials remain required. These are required counts, not confirmed passing
CI results. Independent educational, accessibility and mathematical
acceptance remain outstanding. Full repository identity migration has
not yet been applied. Release HOLD.

## Step-level affine proof verification

The learner can enter an original affine equation in x, then up to twelve
lines of declared algebraic transformations. For example, with
2x + 5 = 13 in the original equation field:

```text
subtract 5: 2x = 8
divide 2: x = 4
```

The endpoint /api/verify-steps parses both sides into exact rational
coefficient/constant pairs. It independently computes the expected
next pair on each side for simplify, swap, add/subtract a rational
constant, and multiply/divide by a nonzero rational constant. A different
operation producing the same solution is not sufficient to pass the
declared rule. Simplification includes expansion and combining affine
terms. The parser does not evaluate executable text. It supports
parentheses and constant denominators, but rejects nonlinear variable
products, variable denominators, powers and out-of-bound arithmetic.
Use explicit parentheses to avoid ambiguous multiplication/division.

For degenerate equations, classify: all or classify: none checks the
constant solution set; classification must be the final step. Each
accepted transformation returns before/expected/actual coefficients
and solution-set preservation evidence. An invalid step returns a
reason and, where the next equation parses, expected/actual evidence.
Unsupported syntax is distinguished from a false transformation.
Later steps are blocked after the first unverified step. Verified
intermediate steps are not a completed proof: completion requires
normalized x isolated on the left and a constant on the right, or
a valid degenerate classification. No general proof certification,
inequality solving, nonlinear theorem proving or independent acceptance
is claimed. The verifier does not change the native solver's scope.

The editor uses local requests and clears stale evidence when the
original equation or proof text changes. No persistent learner record
is introduced. Required coverage adds eight Python verifier methods,
three JavaScript editor tests, one HTTP test and one browser scenario.
The three editor tests passed in the V8 smoke adapter; complete
Python/Node/browser CI remains unconfirmed. The legacy repository
namespace migration remains pending; release HOLD.

## Private adaptive learner practice

The supplemental Academy beginner-bridge practice syllabus is
curriculum/academy/ALGEBRA_PRACTICE.md. Five sequential skill families
cover isolation, division, signed coefficients, exact fractions and
zero-coefficient classification. Each family has 60 deterministic indexed
variants (300 total); an individual session allows up to 60 scored
attempts. The server generates the indexed equation and grades each
submitted answer via the existing exact-rational tutor. It does not
accept a client-supplied grade or store a learner profile. Hint requests
do not return the final answer.

The browser advances a skill after three consecutive correct submissions
without a practice hint. Incorrect or assisted submissions interrupt the
streak. Each displayed exercise has one recorded submission; malformed
answers are not scored. Error-pattern counts are possible numerical
matches, not diagnoses. Session state remains in page memory only.
Reset, workspace clear or reload discards it. Independent tabs have
separate state. No learner identification, grade storage, external model,
course credit, long-term mastery estimate or accreditation is provided.
The practice policy cannot establish absence of outside assistance.

Required coverage adds five Python practice tests (including all 300
generated variants), five JS progression tests, one native HTTP test and
one browser scenario. The five progression tests passed using the V8
smoke adapter. Full native Python, Node and browser validation remains
unconfirmed. The full repository namespace migration remains pending;
release HOLD.

## Privacy, security and accessibility hardening

The local API now enforces loopback binding, strict JSON with duplicate
key, nonfinite value and structural-limit rejection, additional response
isolation headers, generic errors, and Fetch Metadata validation when
present. Local mathematics invokes the deterministic agents without
constructing the external model adapter. OCR strips metadata and feeds
pixel-only PNG bytes through stdin rather than creating an image file.
The browser includes a privacy summary, all-panel reset, navigation
cleanup, keyboard skip link, section navigation, additional focus styles
and reduced-motion support. These are implemented controls, not a
security or accessibility certification. See
[the independent review protocol](WORKSPACE_SECURITY_REVIEW.md).

## Local research evidence inspector

Create a canonical SHA-256 packet from the current affine proof, or
paste a retained JSON packet for replay. The packet contains original
equations and steps, the result fingerprint, status and step count.
Replay validates the envelope and recomputes the result using the
current bounded affine verifier; rehashed false result claims are
rejected. Internally consistent invalid proofs remain invalid.
The packet is portable via explicit copy/paste, not stored by the
application. It contains learner input, so share it only intentionally.
There is no filesystem, database or external network access exposed by
this endpoint. The separate authenticated faculty evidence inspector
remains independent. Same-engine replay is not authenticated provenance,
independent theorem checking or release approval.

Four new privacy tests, four evidence tests, one additional native
HTTP test and two browser scenarios are required. All nine workspace
JavaScript assets passed V8 syntax checks. Full Python/Node/Chromium
runs and actual OCR/speech behavior remain unconfirmed. The ten original
interface categories now have scoped draft implementation or hardening
work, not ten accepted gates. Repository-wide namespace migration and
the combined PR #700/#701 integration remain outstanding. Release HOLD.
