# Normalized proof archive (R14)

ProofArchive is a separate optional SQLite store for immutable candidate
theorem recipes. It stores canonical graphs and recipes as content-addressed
blobs, with a record table binding the native theorem ID, exact profile,
goal identity and blob references. The native dependency list is reconstructed
from the recipe and validated against the original native record digest.
The existing theorem-memory database, identity scheme, indexes and admission
API are unchanged. This is not automatic eviction or compression of the
live theorem store.

```python
from remetheon.memory.theorem_memory import TheoremMemory, INIT_PROFILE
from remetheon.memory.proof_archive import ProofArchive

source = TheoremMemory("theorems.sqlite")
archive = ProofArchive("archive.sqlite")
try:
    cursor = None
    while True:
        page = archive.copy_page(source, after=cursor, page_size=100, work_cap=100)
        if page["status"] != "page_copied":
            break
        cursor = page["next"]
        if page["exhausted"]:
            break
    print(archive.stats())
finally:
    archive.close()
    source.close()
```

Copy only from a stable source snapshot. Copy order is lexicographic native
ID, not insertion time; new IDs inserted behind a saved cursor are missed
until a new scan. Each page is atomic and an allowance denial leaves its
cursor unchanged. Persist the returned cursor externally to resume. Page
size and work allowance are caller-selected renewable grants, not permanent
record ceilings. A quarantined source record becomes an archive tombstone;
rescan to propagate later withdrawals. The source must not be modified
concurrently during copying. The archive is a trusted single-writer local
store, not a backup synchronization or distributed consensus mechanism.

Use candidates(graph, profile=INIT_PROFILE, after=cursor, page_size=100)
for exact retrieval hints. These are not proofs, and a retrieved root
can still have withdrawn or missing dependencies. replay(verifier, rid,
work_cap=10000, check_cap=100) traverses the exact dependency closure
iteratively, freshly verifies each reachable record once and checks both
archive and verifier quarantine. It does not admit records into the
verifier database. If the native source is separate from the verifier,
source quarantine must be synchronized or the source must be used as the
trusted verifier. Replay currently retains the reachable closure in memory;
it is not a constant-memory or fully metered verification algorithm.

Run:
```sh
python -m unittest discover -s tests -p 'test_proof_archive.py' -v
python -m mathos.research.proof_archive_benchmark --sizes 10 100 1000
```

The synthetic benchmark records deduplicated blob payload, canonical
record payload, logical SQLite pages and staging time. Different storage
overheads mean payload reduction does not guarantee reduced disk usage.
No corpus-scale storage or throughput improvement is claimed without
measurements. The benchmark stages synthetic candidates, not actual
kernel proofs. Tests include simulated and pinned Lean lifecycle,
restart, deduplication, resource denial, tampering and withdrawal.
R14 remains partial; measured real proof storage and multi-host external
solver scheduling still require verification and development.
