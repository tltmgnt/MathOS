# REMETHEON — local product integration review handoff

Source baseline: `e2b3eedfb7591202ade2c807f4493c010c54ce9b`.

| Source | Exact head | Faculty workflow | All reported runs |
| --- | --- | --- | --- |
| [#525](https://github.com/tltmgnt/MathOS/pull/525) | `94830fef0fd3003734778b1b26eb9c3ddc75c19c` | [46352543029](https://github.com/tltmgnt/MathOS/actions/runs/46352543029) passed | 18/19 |
| [#528](https://github.com/tltmgnt/MathOS/pull/528) | `9421d126f962f7fc0156c33939c0120ef41d104c` | [46353176363](https://github.com/tltmgnt/MathOS/actions/runs/46353176363) passed | 16/16 |
| [#530](https://github.com/tltmgnt/MathOS/pull/530) | `4dd6b34dac2165b9d0366752db379041b1a90a68` | [46353933346](https://github.com/tltmgnt/MathOS/actions/runs/46353933346) passed | 18/18 |
| [#532](https://github.com/tltmgnt/MathOS/pull/532) | `020af43ff14876f97ec9e990177c6e57583102b7` | [46355152311](https://github.com/tltmgnt/MathOS/actions/runs/46355152311) passed | 11/13 |

No submitted independent review returned for any source. Do not promote on
these results. This branch is a combined draft for Tab 2 examination only.

## Review checklist

- Compare the exact combined tree with all four source heads. Verify unique
  changes retained, shared app routes and tests combined, all roadmap
  historical entries kept. Check no experimental research branch is included.
- Start with an isolated local faculty DB and a trusted research SQLite file.
  Sign in, check sidebar for Research, Chronicle, Evidence and Scholar.
  Confirm reviewer access excludes all research data, while Scholar remains
  authenticated and session-specific. Check logged-out routes and direct URLs.
- Evidence-to-plan download must contain exact record/goal/profile, fixed
  budget, request digest; POST requires CSRF and admin. It must not execute
  anything, import receipts or alter the source. Run the operator CLI only
  with separate explicit approval and trusted preinstalled tools.
- Verify read-only snapshots, no-store, malformed/quarantined evidence,
  revision invalidation, learner isolation, source fidelity and cross-slice
  regression. Real Lean CI covers a small exact goal; it is not mathematical
  novelty, broad semantic refinement or independent scientific verification.
- Review browser behavior, accessibility, privacy, account-switch boundaries,
  resource and OS isolation limitations. Verify the CLI refuses non-loopback
  bind with research configured. No external deployment is authorized.
- Review fresh combined CI, then record attributable Tab 2 findings and
  operator approval before any merge. Do not close originals prematurely;
  confirm their reviewed scopes in the accepted main tree first.
- Exact-main release workflow gaps, branch protection, production identity,
  multi-host operations and funding activation remain outstanding.

## Recovery

The candidate introduces one additive learner-progress table and no theorem
schema migration. Back up the local review SQLite DB before any pilot.
Retain backups and original source PRs; restore the prior accepted code/DB
pair if needed. No data deletion or migration rollback is automatically run.
