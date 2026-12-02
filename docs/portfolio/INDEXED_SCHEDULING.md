# Indexed research scheduling (R14)

IndexedResearch is an opt-in UnifiedResearch subclass. It adds SQLite
expression indexes for the domain and theorem queues, preserving task
identities, existing storage format, lease tokens, central admission and
exact replay. Existing databases are migrated by creating indexes, not
rewriting task records. Use a local disk and trusted local workers.

```python
from mathos.research.indexed_scheduling import IndexedResearch
from mathos.research.domain_router import request

q = IndexedResearch("research.sqlite")
try:
    q.enqueue(request("prime.count", {"n":100}))
    print(q.work_domain("prime-worker",domains=["riemann"]))
    print(q.accept_domain())
finally:
    q.close()
```

Selection uses indexed queued and expired lanes per compatible selector,
choosing the earliest sequence across all lanes. The selected task is
validated before atomic lease assignment. Existing fencing rejects old
tokens. Expired candidates may require sorting; index creation and
maintenance have costs. This does not add multi-host consensus, transport,
or authenticate worker identities. It does not scan incompatible task
bodies for corruption at claim time; separately audit the database.
The existing signed worker exchange and external SAT/RUP adapters are
unchanged.

Run the dedicated tests and synthetic scaling benchmark:

```sh
python -m unittest discover -s tests -p 'test_indexed_scheduling.py' -v
python -m mathos.research.indexed_scheduling_benchmark --sizes 10 100 1000
```

The benchmark measures selected-task identity validation counts, elapsed
wall time of a single filtered claim and logical SQLite page bytes on
separate newly populated databases. It excludes population/index build
time, physical WAL size, proof-record storage and network throughput.
There is no measured speedup claim until actual execution; one measurement
per size is descriptive only. Tests cover migration, compatible FIFO,
expired lease recovery, stale token denial and concurrent local claims.
R14 remains partial; actual proof storage scaling, broader external solver
integration and multi-host fault testing still need work.
