# Academy 2.0 — private evidence and adaptive progression

This is a prerequisite and revision planner, not automated grading, accreditation,
proof verification or a learning-outcome study. The existing courses retain their
original assessments; their single `review` entry represents an instructor's
documented overall review. The ten advanced courses require four lab reviews and
one unseen practical exam each. The common five-dimension rubric supplements,
rather than replaces, any existing course-specific assessment.

## Use the planner

From the repository root (Python 3.10+), choose a private path outside the checkout:

```sh
python -m curriculum.academy.progression --record /private/study.json --init --target math-510
python -m curriculum.academy.progression --record /private/study.json --target math-510
```

The initial plan recommends prerequisites. Add each **actual human-reviewed**
assessment to the local JSON reviews array, preserving previous rows. The last
review of a given assessment supersedes its earlier review, so a later revision
decision can reopen dependent courses. The catalog digest binds the record to its
specific curriculum version; changes require a deliberate instructor review and
migration, not silent reinterpretation.

A review row contains these exact fields:
```json
{
  "course": "math-501",
  "assessment": "week-1",
  "artifact_sha256": "<64 lowercase hex digits of the submitted work>",
  "revision": "<40 lowercase hex digits of the source commit>",
  "reviewer_ref": "<private reference to an actual human review>",
  "rationale": "<actual review rationale>",
  "scores": {"precision": 0, "reasoning": 0, "reproducibility": 0, "falsification": 0, "scope": 0},
  "decision": "revise",
  "critical_defect": true,
  "independent_review_ref": null
}
```

This is a schema illustration, not a valid completed review. Compute the digest
from actual work and retain the associated materials and reviewer decisions in
private storage. Do not commit student submissions, names, grades, references or
keys. No data is sent to a model or external service by the planner.

For each advanced review, an instructor assigns 0–4 per dimension, writes a
rationale, and records whether any critical defect remains. Progression requires
a recorded pass, at least 16/20, scope at least 3, no critical defect and all
transitive prerequisites. The existing agentic Clay review and MATH-510 exam
also require a reference to actual independent review. Review references are
not authenticated by software. A score alone is never a mathematical proof.

The planner recommends prerequisite courses, the first unreviewed lab/exam, or
revision focused on rubric dimensions below 3. A result of
`review_gates_recorded` means the supplied metadata meets the recommendation
rule; it is not an award of course completion. An instructor makes the decision.
Unknown or failed proof replay must be documented; the learner may be assessed
on correctly identifying a limitation, not on claiming an unsupported result.

For educational effectiveness follow [the independent study protocol](EDUCATIONAL_VALIDATION.md).
No external outcome or accreditation claim is made by adding courses.
