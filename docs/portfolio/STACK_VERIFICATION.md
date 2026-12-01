# Ω-103 — stack compatibility and verification triage

Selected parent: #686 head 3dd29735653ec03f0a579802f12c3721a7cd418f.
At initial inspection, the first workflow page reported one successful
general discovery reproducibility workflow (46721171767) and ten queued
workflows. In particular integrated dynamics 46721171765, bounded
evaluation 46721171980 and acceptance register 46721171902 were queued.
The earlier evaluation and integration artifact listings were empty.
No integrated, kernel or evaluation execution result was established.
Local checkout was blocked by DNS resolution of github.com.

## Source-inspection fixes

1. Unified terminal discovery: terminal candidates previously entered
   the agenda and marked a job done without the same unified exact
   verifier used by stream harvesting. A native Lyapunov certificate
   can be valid but outside the declared finite job template. Now found
   or closed results require a certificate and fresh unified replay;
   exhausted results must not carry certificates. Deferral/rejection
   leaves the unified done flag clear. The native checkpoint is not
   rewritten by the gate. The regression constructs a mathematically
   valid but out-of-template checkpoint and requires rejection without
   candidate insertion.
2. Evaluation scoring: candidate replay alone previously credited a
   derived result even when its dependency replay was unconfirmed.
   Hits now require a path of freshly checked edges from a declared
   root (including multi-hop paths). Unconfirmed and orphaned results
   remain in the raw record; they cannot score a target. Regression
   covers deferred ancestors, a checked two-hop path and unknown nodes.
   This aligns scoring with the Ω-101 diagnosis gate.
3. The polynomial regression workflow checks out the exact PR head,
   records that identity, includes the evaluation controls and reacts
   to shared resource and theorem-memory source changes. This is not
   a replacement for merge-commit verification or the pinned kernel
   workflow.

Tests were added but not executed locally. These are code-inspection
findings, not observed CI failures. No new roadmap acceptance,
formal theorem, measured performance improvement or independent
reproduction is asserted. No merge or main mutation.
