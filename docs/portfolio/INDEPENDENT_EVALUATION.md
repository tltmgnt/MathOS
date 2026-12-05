# Independent evaluator and reproduction handoff (R15/R18)

The repository now supplies a **procedure**, not an independent evaluator.
A person or organization outside the development effort must select
cases, attest to their independence, and conduct and document the run.

## Formal corpus

Keep the private corpus and a cryptographically random salt outside
the public repository until disclosure is appropriate. A corpus is
a JSON object with version `mathos-formal-evaluation-corpus/v1`,
evaluator (declared identifier), and cases. Each case contains id,
domain, profile, graph, provenance and scope. Graphs must be supported
closed theorem-memory obligations. All seven research-domain labels
must occur and exact native goal IDs must be unique. Domain labels
are declared metadata, not a semantic classification or difficulty test.
Reviewers must verify genuine relevance and difficulty independently.
Do not use a Millennium open problem as a purported known-answer case.

For example, in a private directory with an evaluator-chosen corpus:

```sh
python -c 'import secrets; print(secrets.token_hex(32))' > salt.txt
python -m mathos.research.independent_evaluation commit --corpus private.json --salt-file salt.txt --source-sha "$(git rev-parse HEAD)" --registration "actual registry reference" --work-cap 100000 --check-cap 100 > commitment.json
```

The commitment binds corpus, salt, selected source SHA, declared
registration and per-case instrumented allowances. Publish the commitment
and the approved experimental plan in a durable timestamped registry
before challenge release. The API cannot authenticate registration
or prove that no case was previously seen. Use meaningful actual
registration metadata, not the example placeholder.

```sh
python -m mathos.research.independent_evaluation challenges --commitment commitment.json --corpus private.json --salt-file salt.txt > challenges.json
```

Send the challenge projection to the evaluated system only when the
evaluation starts. It contains exact graphs, profiles, case IDs and domain
labels, not private provenance and scope. The candidate returns a JSON
object with version `mathos-formal-submission/v1`, commitment (the
commitment ID), system (declared identifier), and packets (mapping case
IDs to portable R21 proof packets). A missing key is an unresolved case.

On the trusted evaluator checkout:

```sh
python -m mathos.research.independent_evaluation evaluate --commitment commitment.json --corpus private.json --salt-file salt.txt --submission submitted.json --checker-timeout 60 --mathlib-root /path/to/pinned/mathlib > formal-report.json
```

The report retains every case, exact goal, replay outcome and declared
evaluator. Only fresh replay of a matching packet counts. It does not
measure autonomous proof-search effectiveness: candidate-generation
resources, matched search baselines, wall time and exact policy need
separate preregistration. The checker timeout is per checker invocation,
not a whole-case wall deadline. Instrumented allowances are not complete
resource accounting. Review the exact code and trusted dependencies
before running; this is not a sandbox. No theorem is automatically
admitted to the receiver's database.

## Independent reproduction of the lab pilot

A separate evaluator obtains the selected source, frozen plan, corpus,
and original report. Verify published artifact hashes, re-run the lab
procedure on a clean checkout, and compare:

```sh
python -m mathos.research.independent_evaluation compare --frozen frozen.json --corpus corpus.json --original report.json --reproduced rerun.json --reviewer "actual reviewer" --disclosure "actual relationship to project" > comparison.json
```

The comparator checks both reports' content hashes and recomputes
complete event-derived aggregates. It retains exact status/observation
discrepancies and records time and environment differences separately.
Identical reports alone are not evidence of a separate execution.
Publish the original and independently generated artifacts, comparison,
methodology, deviations, reviewer's affiliation and acceptance decision.
Neither identity nor independence is authenticated by this tool.

R15 and R18 remain blocked for actual external evidence. This handoff
reduces preparation work but cannot substitute for a genuinely
independent evaluation. Synthetic test cases validate the procedure only.
