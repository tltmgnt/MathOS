# Portable proof-assistant replay packets (R21)

The v1 packet exports the exact dependency closure of a theorem-memory
record after fresh verification. Each entry binds the immutable recipe
and graph, goal ID, regenerated Lean source SHA-256, pinned Lean version,
and approved transitive axiom list. Mathlib entries also bind the pinned
revision and lake manifest digest. Records are ordered dependencies first,
root last. Extra, duplicate, missing or cross-profile records are rejected.

A recipient supplies a trusted TheoremMemory verifier configured for the
same pinned environment. The receiver regenerates source from the
reviewed data-only recipes and rechecks every record; no packet-supplied
raw Lean text is executed. Replay does not insert imported records in
the receiving database. A quarantine in that database blocks replay.

```python
from mathos.research.kernel_replay_packet import export_packet, replay_packet

# source and receiver are configured trusted TheoremMemory instances.
# rid is an existing theorem record ID; commit is the actual source SHA.
export = export_packet(source, rid, source_sha=commit, work_cap=100000, check_cap=100)
if export["status"] == "kernel_packet_exported":
    result = replay_packet(receiver, export["packet"], work_cap=100000, check_cap=100)
    print(result)
```

The caller chooses renewable allowances; a complete closure replay is
atomic and may require a larger grant. The declared source commit is
metadata, not remote attestation. Hashes and structural audit alone do
not establish proof validity, authenticity, independent reproduction,
or release approval. A receiver cannot infer a quarantine maintained
only by a separate database. Strict version and source-hash matching
may reject replay after generator changes even if the theorem is true.
This does not verify the entire executable algorithm in Lean.

Run the unit tests with
`python -m unittest discover -s tests -p 'test_kernel_replay_packet.py' -v`.
Actual Init replay requires `MATHOS_TEST_LEAN=1` and pinned Lean 4.14.0;
Mathlib replay requires `MATHOS_MATHLIB_ROOT` pointing to the trusted
pinned checkout with built dependencies. CI is configured for both.
R21 remains partial until actual results and acceptance review are recorded.
