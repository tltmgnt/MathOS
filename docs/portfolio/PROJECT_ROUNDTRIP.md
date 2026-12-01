# Integrated project worker assurance

The entire project stack is now ancestral to main. This regression composes
the existing project catalog/worker adapter, managed signed leases, private
TLS 1.3 file transport, Linux supervisor subprocess, and exact central Lean
replay, using fresh synthetic stores on a single machine. It uses a real
pinned Lean backend, not a mock. Disposable CA and dual-role leaf certificates
are generated exclusively in a temporary directory. The test transfers
both directions over loopback with pinned peer certificates and file digest
checks, keeps identical jobs in separate project stores, denies wrong-project
acceptance, checks no central admission before acceptance, rejects consumed
lease reuse and verifies quarantine makes the admitted root stale. The task
is the trivial closed proposition True; no frontier theorem is established.

The test exercises the transport's real send and single-connection accept
primitive on an ephemeral loopback port rather than the receiver CLI's
bind/argument parsing. Other tests exercise those components separately.
The supervisor is executed through its actual CLI. The central project
adapter is called directly. No human project session, production PKI,
physical second host, remote network or service is tested by this regression.
No production credentials or provider calls.

## Run

Use Linux, Python 3.11, OpenSSL TLS 1.3, the existing app requirements and
Lean 4.14.0 already installed and pinned in the operator-approved environment.
From repository root:

    MATHOS_TEST_LEAN=1 python -m unittest discover -s tests -p test_project_worker_roundtrip.py -v

Without the explicit Lean test opt-in the test skips. With opt-in, absence
of Linux/OpenSSL/Lean is a failure. The existing competitive-gaps workflow
installs the pinned Lean toolchain and application dependencies, then runs
this test with the opt-in. No external prover service or additional schedule
is introduced. CI pass is scoped test evidence only, not independent review.

## Release checkpoint

Main observed 59db4cfe323fba7ffc0b50867cb9e923743a972a. All five merge commits
for #546/#549/#552/#553/#556 confirmed ancestral; #556 final source head
8/8 reported successes including faculty 46413288034. No open PRs at audit.
Current main: 11 reported push runs passed plus one scheduled discovery run.
Of the five fixed consolidation workflows, proof-analysis-tests, topo406-tests
and tect-evidence have exact-main successful push runs; mathlib-theorems and
competitive-gaps are missing. Scheduled runs do not satisfy that gate.
Main remains unprotected; no independent review returned for #556.

Tab 2: independently execute this regression at the exact candidate head;
record runtime, test output and SHA. Then execute approved separate-host
rehearsal with distinct service identities, network isolation, real PKI
rotation/revocation, worker process recovery, bounded quotas and exact replay.
Review security, production identity and backup restoration separately.
No gate closes merely because the integrated local regression succeeds.
No infrastructure provisioned, costs authorized or external hosting enabled.
