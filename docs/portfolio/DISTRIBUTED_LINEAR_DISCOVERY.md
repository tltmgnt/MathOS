# Portable distributed linear discovery (R14)

The optional LinearDiscovery coordinator extends the external rational
linear certificate route with signed data-only request/response packets.
It is separate from native theorem and domain queues; it does not modify
their schemas or grant Lean kernel assurance.

```python
from mathos.research.external_linear_certificates import problem
from mathos.research.distributed_linear_discovery import LinearDiscovery, respond

# Load distinct high-entropy 32-byte keys from an approved secret store.
# In a real deployment the worker receives only its own key.
q = LinearDiscovery("central-linear.sqlite", keys)
try:
    task = q.submit(problem(1,[{"a":["1"],"b":"0"},{"a":["-1"],"b":"-1"}]))
    request = q.issue("worker-a", lifetime=300, timeout_ms=10000)
    # Transfer request as JSON over an operator-managed encrypted channel.
    response = respond(request,"worker-a",keys["worker-a"])
    # Transfer response back; do not share the central SQLite file.
    q.stage(request,response,"worker-a")
    print(q.accept(work_cap=100000))
    print(q.replay(task,work_cap=100000))
finally:
    q.close()
```

The request binds the problem identity, full rational system, worker,
nonce, issue/expiry times and solver timeout. Request/response HMAC
domains are distinct from the existing theorem exchange. The central
SQLite store binds the current nonce and key fingerprint. Staging consumes
the live lease exactly once. A signed certificate is not evidence:
central exact Fraction replay must validate it before a verified
state is recorded. Fresh replay checks the problem and evidence IDs,
certificate arithmetic and withdrawal status. No kernel proof is implied.
Optional kernel replay is available separately via the external linear
certificate module.

Jobs are deduplicated by system identity, selected FIFO, and expired
leases are reclaimable. One outstanding live lease per worker. An
unresolved reply is deferred; invalid certificates are rejected.
Replay allowance exhaustion leaves the candidate staged for a renewed
grant. The operator must grant enough work for the oldest staged item;
this version does not bypass a deferred head-of-line item. Explicit
retry is required for deferred, rejected or withdrawn jobs. Withdrawn
certificate IDs cannot be readmitted by retrying the same witness.
A different exact witness can be considered separately.

Use distinct worker secrets dedicated to this protocol. Keys are not
persisted in the coordinator; fingerprints are. Restart with the
trusted current key configuration. Replacing or removing a key makes its
old lease unavailable for staging under the new configuration; the task
can be reclaimed after expiry. Do not reuse or restore old keys. This
is not a persistent key-generation registry, unlike ManagedWorkers;
rollback protection and revocation enforcement across deployments are
operator responsibilities. Pending staged data is still subject to
mathematical verification, regardless of worker key changes.

The existing managed envelope byte limit, lease-lifetime policy, and
signed per-solver-call timeout are transport/execution safeguards, not
mathematical size ceilings. There is no automatic network transport,
remote process provisioning, sandbox, whole-host resource accounting,
or distributed consensus. Synchronize trusted clocks, protect the
central DB and use authenticated encrypted transport. Use one trusted
central coordinator; workers never access its database. No actual
two-host experiment has been conducted.

Run the regression controls:
```sh
python -m unittest discover -s tests -p 'test_distributed_linear_discovery.py' -v
```
The standalone external-linear CI workflow installs pinned optional Z3
and exercises two worker labels, independent packet generation, restart,
expiry, wrong-key and stale-response rejection, tampering, renewed
verification and withdrawal. These are local tests, not evidence of
production distributed scalability. R14 remains partial.
