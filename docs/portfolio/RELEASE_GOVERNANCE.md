# REMETHEON release governance — proposed operator policy

This is an additive read-only audit, not a deployment gate or modification of
the original mathematical consolidation verifier. It fixes the project PR
scope and expected targets, requires both exact source-head and merge
ancestry, and reuses the existing five exact-main mathematical checks plus
the faculty workflow. It reports current main's protected flag and checks
that main and that flag did not change during inspection. GitHub HTTPS and
maintainer-provided workflow definitions are trusted. A protected flag does
not establish that particular policies are effective. No protection setting
is modified. No workflow is dispatched by the audit.

Run from repository root using public metadata or an approved read-only
MATHOS_GITHUB_TOKEN (never put the token in arguments or reports):

    python -m mathos.research.release_governance FULL_MAIN_SHA --approve-live-read

Exit 0 means the scoped automated evidence and separate-account review
coverage were observed and protection was reported; 2 means an observed
gap; 1 means incomplete/unavailable/noncurrent inspection. No exit status
authorizes release or changes any mathematical acceptance gate. Review
coverage requires a pre-merge approval of the exact PR source head from a
human GitHub account with MEMBER/OWNER/COLLABORATOR association, different
from author and merger, with no latest unresolved change request among
other accounts. Dismissed approvals do not count; at most 99 returned reviews
per PR, otherwise fail closed. Comments do not override decisive reviews.
These are conservative account-level observations, not proof of human
independence or authority at the historical instant. No post-merge review
is retroactively treated as pre-merge approval. Squashed-away source ancestry
does not count. The CLI returns review IDs, not review text or account names.
Live read requests are bounded individually, not by a global wall deadline.

## Current gaps and operator decisions

At the cycle XIX checkpoint main 5f08d7ca6e317cac52d9b98fb37e91e31003123a
has six successful push workflows. The required TOPO-406 and TECT evidence
passed; Mathlib, competitive-gaps and proof-analysis exact-main runs absent.
The faculty workflow is also missing on this exact main. #564 is a draft
with 13/13 reported source CI success and no submitted reviews. Main is
unprotected and rulesets empty. #563 is a separate research draft.
Do not substitute PR CI or earlier main runs for exact-main results.

Mathlib and competitive-gaps currently use path-filtered PR triggers plus
workflow_dispatch. Proof analysis has a path-filtered main push trigger
plus manual dispatch. Faculty likewise supports manual dispatch.
This candidate deliberately does not broaden automatic triggers (Mathlib
has many 45-minute jobs). Before release, the operator reviews GitHub
Actions budget and approves a finite set of existing workflow_dispatch
runs against main, after verifying its exact SHA; recheck afterward and
do not substitute a newer SHA. No live provider activation or extra
automatic schedules. Existing checks and rejection controls unchanged.

Proposed, **not applied**, repository policy for operator review:
- protect main against direct pushes, force pushes and deletion; require PRs;
- require review from authorized non-author reviewers, dismiss stale
  approvals and require approval of the last reviewable push;
- require selected stable job checks, resolve conversations, restrict bypass,
  and verify ruleset applicability with an actual rejection rehearsal;
- separate scientific Tab 2 review from release approval and retain exact
  commit, runtime, commands, artifacts, limitations and reviewer evidence.
- resolve conditional/path-filtered check requirements before enabling
  required checks; avoid a deadlocked merge policy. Review CI cost and
  runner trust, credential scopes, dependency pinning and rollback.
No retroactive independent review can be manufactured for historical
merges. Record new, separately operated verification at the current exact
release; retain any unresolved observations. OIDC/MFA, service isolation,
actual two-host acceptance and security review remain separate prerequisites.

Synthetic unit tests validate negative controls, not live approvals.
The original mathematical consolidation scope and acceptance semantics
remain unchanged. No new release gate is promoted.
