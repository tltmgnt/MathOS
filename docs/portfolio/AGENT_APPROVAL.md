# Local agent approval and audit gate (R26)

ApprovalGate wraps the existing AgentOrchestrator for trusted single-dispatcher
operation. Configure distinct operator, reviewer and auditor labels at a
trusted identity boundary. An operator requests one exact dispatch, including
the current cursor, next agent, lease and work/check grant. A reviewer
explicitly approves or rejects that request. Only the original operator can
consume an approved request. An altered cursor invalidates stale requests.

```python
from mathos.research.agent_approval import ApprovalGate

# dispatcher is an existing AgentOrchestrator.
gate = ApprovalGate(dispatcher, {
    "operator": "operator", "reviewer": "reviewer", "auditor": "auditor"
})
request = gate.request("operator", work_cap=10000, check_cap=10)
# A trusted human reviewer inspects request["dispatch"] before deciding.
# The following line illustrates the explicit approval call, not a real approval.
gate.decide("reviewer", request["request"], approve=True)
result = gate.execute("operator", request["request"])
report = gate.audit("auditor")
# Preserve report["anchor"] outside the queue database.
```

Denied role checks, approval decisions, consumption and completion are recorded.
Approval is consumed durably before dispatch, not after successful execution.
A crash may leave an uncertain consumed attempt; it must not be automatically
repeated. Inspect the queue and obtain a new approval if appropriate.

The hash-linked audit log detects edits relative to a retained trusted anchor.
An anchor includes project, sequence and digest; an auditor can supply it to
audit() to detect truncation or alteration of that prefix. Without an external
anchor a database writer can rewrite or truncate the entire chain. The log
stores role labels, request grants, outcome status and event digests, not
candidate payloads or raw exception messages. Use pseudonymous labels.

This is an opt-in application-level permission boundary, not authentication
or a production security perimeter. Callers with direct Python/SQLite access
can bypass it, and a malicious database writer can rewrite local records.
Use a single trusted dispatcher and serialize gate operations; there is no
cross-process lock spanning approval consumption and actual dispatch. An
approval binds the next scheduling turn, not all mutable queue contents or
a publication decision. Existing proof replay remains mandatory. Do not
automatically map arbitrary incoming actor strings to trusted identities.

Run the regression tests with:

```sh
python -m unittest discover -s tests -p 'test_agent_approval.py' -v
```

R26 remains partial pending verification, authenticated operator integration,
broader gate coverage and documented human acceptance.
