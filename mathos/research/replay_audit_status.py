"""Fail-closed status mapping for portable proof audit gates."""


def audit_failure(root_report, expected):
    """Return None only for the required audit status, otherwise a failure.

    A resource deferral is retryable, not evidence of invalid mathematics.
    Structural and quarantine failures block reproduction; checker failures
    remain unconfirmed. Unexpected statuses never confer proof authority.
    """
    if expected not in ("structural_only", "kernel_checked"):
        raise ValueError("invalid expected audit status")
    if type(root_report) is not dict:
        raise ValueError("invalid audit root report")
    status = root_report.get("status")
    if status == expected:
        return None
    if status == "deferred":
        return {"status": "deferred", "reason": root_report.get("reason", "resource_limit"),
                "audit": root_report}
    if status in ("structural_error", "index_inconsistent", "quarantine_blocked"):
        return {"status": "rejected", "reason": "audit_" + status, "audit": root_report}
    return {"status": "replay_unconfirmed", "reason": "audit_status_mismatch",
            "audit": root_report}
