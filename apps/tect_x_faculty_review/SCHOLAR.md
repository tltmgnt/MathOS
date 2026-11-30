# Remetheon Scholar — local self-study preview

Use the existing invitation-only review application. Sign in and visit
http://127.0.0.1:8765/scholar. No new account provider, public enrollment,
paid model, external deployment, or proof engine is introduced.

Scholar lists the existing 12 TECT-X teaching sessions in six-week order.
A lesson is available only if its current round has teaching-approved status,
an approval decision, two distinct positive reviews and educational scope.
Initially all seeded lessons await review. This is an intentional empty state,
not a failed integration or a claim that faculty approval has occurred.

Available lessons show the original review excerpt, objective, source heading,
and an optional exercise from the repository's existing companion workbook.
The lesson decision does not approve the separate workbook or original DOCX in
their entirety. The original DOCX preserves equations omitted by extraction;
the preview renders workbook LaTeX source as text, not typeset mathematics.
No answer keys, automatic grading, new learner-generated text or proof
certification are provided. Exercise/meeting mapping is a proposed ordinal
1.1–6.2 correspondence, not a new approved curriculum sequence.

GET /api/scholar/v1/course returns the current authenticated user's course.
POST /api/scholar/v1/lessons/{lesson_id}/completion accepts a current content
digest and strict boolean completed with the existing session CSRF token.
The server selects the learner from the authenticated session. Completion is
idempotent, self-reported and bound to the exact lesson round/content digest
(including companion text). A revision or change to the companion invalidates
the current completion display; old round records are retained unless the
learner undoes completion on the current version. Progress is not written to
the shared faculty event feed or audit export. It resides in a separate table
inside the local review DB, never in theorem memory.

Existing review roles are reused; there is no separate student role or
production privacy/retention policy. Use only trusted local accounts until
independent privacy, accessibility, browser and security reviews are complete.
No external deployment is authorized.

The browser checks the currently signed-in account against the displayed
course before sending a completion request; the server derives identity
from the session and checks CSRF. Companion text is read once per progress
transaction to avoid a mixed version within a single response.
