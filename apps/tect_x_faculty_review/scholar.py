"""Scholar projection of the existing faculty curriculum, not a proof engine."""
import hashlib
import json
from pathlib import Path
import re

LESSON_IDS = tuple(f"lesson-meeting-{week}{slot}"
                   for week in range(1, 7) for slot in ("a", "b"))
WORKBOOK = Path(__file__).resolve().parents[2] / "curriculum" / "tect_x_zeta_tda_standalone" / "EXERCISES.md"
SCOPE = "self-reported study completion only; no grading, credential or mathematical certification"


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


def companion_exercises():
    """Return original workbook sections, explicitly outside the review gate."""
    try:
        with WORKBOOK.open("rb") as handle:
            raw = handle.read(262145)
        if len(raw) > 262144:
            return {}
        text = raw.decode("utf-8")
    except (OSError, UnicodeError):
        return {}
    matches = list(re.finditer(r"(?m)^\*\*(\d+\.\d+) — ", text))
    result = {}
    for i, match in enumerate(matches):
        end = matches[i+1].start() if i+1 < len(matches) else len(text)
        section = re.split(r"(?m)^## ", text[match.start():end], maxsplit=1)[0].strip()
        if section and len(section) <= 12000:
            result[match.group(1)] = section
    return result


def course(con, user_id, *, exercises=None):
    """Caller owns a consistent read or write transaction."""
    if exercises is None:
        exercises = companion_exercises()
    rows = {row["id"]: row for row in con.execute("""
        SELECT c.id,c.title,c.week,c.goal,c.body,c.source_section,c.proof_scope,
               c.evidence_url,c.status,c.round,
               (SELECT COUNT(DISTINCT r.reviewer_id) FROM reviews r
                 WHERE r.claim_id=c.id AND r.round=c.round
                   AND r.verdict='approve_teaching') AS approvals,
               EXISTS(SELECT 1 FROM decisions d WHERE d.claim_id=c.id
                  AND d.round=c.round AND d.decision='approve_teaching') AS approved
        FROM claims c WHERE c.category='lesson' AND c.id IN (""" +
        ",".join("?" for _ in LESSON_IDS) + ")", LESSON_IDS)}
    lessons = []
    for i, lid in enumerate(LESSON_IDS):
        row = rows.get(lid)
        slot = {"id": lid, "week_number": i//2+1, "meeting": "AB"[i%2]}
        if row is None:
            lessons.append({**slot, "available": False, "editorial_status": "missing"})
            continue
        eligible = (row["status"] == "teaching_approved" and row["approved"]
                    and row["approvals"] >= 2 and row["proof_scope"] == "EDUCATIONAL_CONTENT")
        slot.update(title=row["title"], round=row["round"], editorial_status=row["status"],
                    available=bool(eligible))
        if eligible:
            content = {k: row[k] for k in ("id","title","week","goal","body",
                                           "source_section","proof_scope","evidence_url","round")}
            exercise_id = f"{i//2+1}.{i%2+1}"
            companion = exercises.get(exercise_id)
            # The workbook is a distinct companion, not covered by lesson approval.
            content["companion_exercise"] = ({"id": exercise_id, "text": companion,
                "source": "curriculum/tect_x_zeta_tda_standalone/EXERCISES.md",
                "editorial_status": "separate companion; not approved by lesson decision"}
                if companion is not None else None)
            digest = _hash(content)
            done = con.execute("""SELECT completed_at FROM scholar_completion
                WHERE user_id=? AND lesson_id=? AND lesson_round=? AND content_digest=?""",
                (user_id, lid, row["round"], digest)).fetchone()
            slot.update(content=content, content_digest=digest, completed=done is not None,
                        completed_at=done["completed_at"] if done else None)
        lessons.append(slot)
    available = sum(item["available"] for item in lessons)
    completed = sum(item.get("completed", False) for item in lessons)
    return {"version": "scholar-course/v1", "title": "AI, Zeta Functions, and Topological Data Analysis",
            "scope": SCOPE, "viewer_id": user_id, "source_note": "Lesson excerpts may omit native Word equations; consult the original DOCX. Companion workbook is distinct and not covered by lesson approval.",
            "mathematical_proof_certified": False, "lessons": lessons,
            "total_lessons": len(LESSON_IDS), "available_lessons": available,
            "completed_available_lessons": completed}
