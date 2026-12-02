# Autonomous Clay research sessions

This optional automation extends the manual guarded workflow. It does not remove the proof-certification boundary. AI arguments, citations and conjectures remain unverified data.

## Enable

After this implementation is reviewed and merged into main, configure Actions:

- Secret `MATHOS_OPENAI_API_KEY` and variable `MATHOS_OPENAI_MODEL`, as for the existing manual workflow.
- Repository variable `MATHOS_AUTONOMOUS_RESEARCH=true` to enable the daily schedule (10:17 UTC; GitHub scheduling can be delayed). Unset or change it to stop scheduled paid runs.
- Optional repository variable `MATHOS_AUTONOMOUS_PUBLISH=true` to publish candidate JSON to dedicated branches and open draft PRs. Repository Actions settings must permit GitHub Actions to create pull requests. Without publication, the report remains a downloadable artifact; no durable checkpoint branch is updated.

Manual runs: Actions → Clay autonomous research (bounded) → Run workflow on main. Choose one track or auto and 1–3 rounds. No API key is read in pull-request jobs. The schedule is opt-in, and the original manual workflow still exists.

## Implementation

One session per scheduled day, rotating by UTC weekday through the seven registered research tracks. Default two rounds: at most seven model calls (one planner and three per revision); manual three rounds allows ten. Existing early rejection/review stop conditions remain. Every model response is bounded by the existing 1800-token ceiling. Set a provider-side spending limit too: call counts and output limits do not fix monetary cost. Sessions do not run concurrently within this new workflow; the separate original manual workflow has its own limits.

Before a live call, trusted Python regressions and independent pinned Lean 4.14.0 baseline replay run. The finite-claim verifier and registered lemma witness checker are separate from the model. They do not verify the new candidate's argument.

Each track's checkpoint is the latest report in `autonomous/clay/<lowercase-track>`, at `docs/research/autonomous-candidates/<lowercase-track>.json`. Its Git history preserves prior published attempts. The next session reads only that JSON blob (or the same path on main if the checkpoint branch was deleted after a merge); it checks source hashes, track, exact route and claim, proof-status flags and response schema before feeding bounded excerpts of the last proposal and criticism to the model. Changed source or focus starts a fresh attempt; malformed or promoted checkpoints fail closed. No arbitrary model-generated commands or code are executed. This is cross-session critique-based continuation, not a global optimality or progress guarantee.

Publication is a separate job without the OpenAI key. It validates the JSON against the trusted checkout, commits exactly one fixed data path via Git plumbing, rejects unrelated branch changes or a moved checkpoint, pushes without force, and opens a draft PR if needed. GitHub's default token may prevent automatic PR creation or follow-on workflow runs, depending on repository settings; the data branch and artifacts are still retained if the push succeeded. No automatic merge, proof register updates, or promotion. Existing kernel and independent review requirements remain mandatory for any theorem claim.

## Review

A candidate is NOT_CERTIFIED even if baseline CI passed. The model does not generate or execute arbitrary Lean/Python code. Novel theorem formalization, counterexample execution for new model proposals, general-purpose automated code repair and independently checked proof admission are separate future work; they are not implemented by this session runner. The workflow has not demonstrated a new theorem or solved a Millennium problem.
