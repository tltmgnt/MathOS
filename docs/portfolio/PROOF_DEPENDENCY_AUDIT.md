# Formal proof dependency integrity audit (Ω-098)

This read-only developer audit supplements TheoremMemory's existing
fresh transitive replay and quarantine enforcement. It does not replace
the native checker or repair the database.

## Interface

    from remetheon.memory.proof_dependency_audit import audit, impacted
    report = audit(memory, [root_id], work_cap=100000, check_cap=40)
    roots = impacted(report, dependency_id)

Supply an explicit nonempty roster of unique theorem-record SHA-256
identities and an idle memory connection. The audit follows recipe
dependencies, not the rebuildable SQL index. For each reachable record
it recomputes the content identity, checks profile and goal binding,
derives the dependency list from the recipe, compares the outgoing
index edges, and records quarantine. An iterative postorder traversal
checks cross-profile edges and back-edges. Corrupt or missing bodies
are reported rather than treated as valid premises.

Each structurally clean root is freshly replayed via the native
TheoremMemory API, including transitive dependencies. The returned
root identity, exact record and checker contract are checked. Structural
inspection deliberately includes quarantined bodies for diagnostic
purposes; no quarantined record becomes usable proof evidence.

## Root classifications

- structural_error: corrupt/missing record, inconsistent profile or cycle
- quarantine_blocked: a reachable record is quarantined
- index_inconsistent: missing or extra dependency index edges
- structural_only: no checker allowance requested
- deferred: cooperative work or checker allowance exhausted
- replay_unconfirmed: native checker did not return matching evidence
- replay_error: native replay/binding error
- kernel_checked: successful fresh native replay of the root

Index inconsistencies block this audit's kernel path even when native
recipe-based replay could still succeed. None of the non-success states
is a mathematical refutation. The audit does not mutate or quarantine
records automatically. Different roots share the structural cache
and resource allowance, but each native replay rechecks its own closure.
Budget exhaustion may leave incomplete reachability information.

The report has a canonical digest, checked by impacted(). The digest
detects ordinary changes, not malicious recomputation. impacted()
reports historical affected roots in this explicit roster only, not
all theorems in the store; omissions after incomplete traversal are not
evidence of independence. An index-only extra edge is not a proof
dependency. Fresh auditing is required after quarantine or store changes.

Single trusted writer, trusted pinned backend, cooperative budget,
not a hard memory/time cap, cryptographic authentication, formal
refinement proof or global database integrity guarantee.

## Regression controls

Simulated-backend tests cover a shared multi-level dependency chain,
missing/extra index edges, quarantine propagation even with a missing
index edge, record tampering, wrong checker goal, checker unavailability,
zero work and insufficient checker budget, and report digest tampering.
Separate conditional real Lean and Mathlib tests exercise a native
composed proof and composed Lyapunov identity proof before and after
quarantine. The Mathlib proof concerns rational identities, not an
analytic stability theorem.

Registered in the existing pinned theorem workflow. Execution pending.
At the Ω-098 initial inspection the Ω-097 integrated audit workflow
46717907185 remained queued; no successful integrated artifact was
observed. No new acceptance credit or external reproduction claimed.
