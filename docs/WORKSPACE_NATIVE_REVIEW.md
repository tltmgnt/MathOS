# MathOS native workspace review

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
