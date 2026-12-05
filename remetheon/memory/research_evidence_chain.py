"""Portable research accounting manifests, not self-contained proof archives."""
from remetheon.memory.governed_research import replay_session_receipt
from remetheon.memory.research_session_log import ResearchSessionLog, validate_session_rows, _json
from remetheon.memory.theorem_memory import _digest


def export_evidence_chain(log):
    if not isinstance(log, ResearchSessionLog):
        raise ValueError("expected research session log")
    state = log.snapshot()
    body = {"schema": "mathos.research-evidence-chain/v1",
            "contract": log.contract, "sessions": state["sessions"],
            "chain_head": state["chain_head"]}
    return {**body, "export_id": _digest(body)}


def validate_evidence_chain(bundle, *, expected_head=None):
    """Validate reported accounting without a theorem database.

    A separately retained exact head detects replacement/truncation relative
    to that checkpoint. An unanchored hash is not authentication.
    """
    if type(bundle) is not dict or set(bundle) != {
            "schema", "contract", "sessions", "chain_head", "export_id"}:
        raise ValueError("invalid evidence envelope")
    if bundle["schema"] != "mathos.research-evidence-chain/v1":
        raise ValueError("unknown evidence schema")
    sessions = bundle["sessions"]
    if type(sessions) is not list or len(sessions) > 1024:
        raise ValueError("invalid evidence session count")
    content = {k: v for k, v in bundle.items() if k != "export_id"}
    if _digest(content) != bundle["export_id"]:
        raise ValueError("export identity mismatch")
    rows = []
    for session in sessions:
        body = {k: v for k, v in session.items() if k != "checksum"}
        rows.append((body["seq"], _json(body), session["checksum"]))
    state = validate_session_rows(bundle["contract"], rows)
    if state["chain_head"] != bundle["chain_head"]:
        raise ValueError("chain head mismatch")
    if expected_head is not None and state["chain_head"] != expected_head:
        raise ValueError("retained anchor mismatch")
    return {**state, "export_id": bundle["export_id"],
            "anchor_matched": expected_head is not None,
            "current_proofs_verified": False}


def replay_evidence_chain(context, bundle, *, expected_head=None,
                          check_cap=128, work_cap=500_000):
    """Freshly replay only the latest completed receipt, if present.

    Earlier receipts remain historical reports, not current validity claims.
    A trailing interruption is exposed even when the earlier receipt matches.
    The supplied database must contain the exact mathematical records.
    """
    state = validate_evidence_chain(bundle, expected_head=expected_head)
    contract = bundle["contract"]
    if any(contract[k] != value for k, value in (
            ("goal", context.goal_id), ("profile", context.profile),
            ("conditional_graph", context.conditional_graph))):
        raise ValueError("different mathematical objective")
    completed = [s for s in state["sessions"] if s["status"] == "completed"]
    latest = completed[-1] if completed else None
    replay = (None if latest is None else replay_session_receipt(
        context, latest["receipt"], check_cap=check_cap, work_cap=work_cap))
    return {"export_id": state["export_id"], "chain_head": state["chain_head"],
            "anchor_matched": state["anchor_matched"],
            "latest_completed_seq": None if latest is None else latest["seq"],
            "trailing_incomplete": bool(state["sessions"] and
                state["sessions"][-1]["status"] != "completed"),
            "pending": state["pending"], "replay": replay,
            "current_proofs_verified": bool(replay and
                replay["status"] == "matched_checked_portfolio"),
            "historical_execution_authenticated": False}
