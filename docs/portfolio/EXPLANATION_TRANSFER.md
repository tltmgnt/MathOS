# Explanation quality and reasoning transfer pilot (R22)

The frozen v1 dataset contains 12 newly written elementary mathematics
questions in six families, with one source and one transfer question per
family. The dev split contains finite differences, prime counts and graph
cycles. The test split contains ideal membership, linear independence and
finite-field counting. Each split has six items. Families cannot cross
splits, transfer parents must exist in the same family and split, and
duplicate normalized prompts are rejected. This does not detect all
semantic duplication or contamination.

The dataset and answer key are public developer-authored fixtures, not
independent unseen evaluation. The candidate-facing prompt projection
omits answers and keys but cannot make a public corpus secret. Dataset
identity hashes its complete canonical JSON, including rubric and keys.

Generate the prompts:

```sh
python -m mathos.research.explanation_transfer --split test
```

Submit a JSON object with version "mathos-explanation-submission/v1",
dataset (the hash from prompts), split, system (a declared identifier),
and answers (a list of id, status, answer, explanation). Status is
"answered" with an exact integer or boolean and nonempty explanation,
or "abstained" with null answer. Omitted items are missing, not silently
excluded. Run:

```sh
python -m mathos.research.explanation_transfer --split test --submission answers.json
```

Exact answers are scored independently of explanation quality. A transfer
pair is correct only if its source and target are both correct. Counts
retain missing/abstained cases and all transfer pairs in denominators.
A test oracle copying keys is a scoring control, not an evaluated system.

For explanation quality, a reviewer supplies a JSON object with version
"mathos-explanation-review/v1", dataset, submission (canonical SHA-256
of the exact submission), reviewer (declared identifier), and scores.
Each score is an item id, ratings (four integer values 0–2), and a
nonempty rationale. The rubric dimensions are mathematical correctness,
justification, assumption scope and clarity. Zero means absent or
materially wrong; one means partially satisfactory; two means correct
and sufficient. Report reviewed count and the per-dimension sum and
maximum only for actually reviewed items. No review means no prose
quality score. Review binding does not authenticate the reviewer or
establish independence; human ratings are not kernel proofs. Supply
the file with --review review.json.

Regression tests:
```sh
python -m unittest discover -s tests -p 'test_explanation_transfer.py' -v
```

R22 remains partial. A genuinely independent held-out corpus must be
prepared and frozen by an external evaluator, with access controls,
reviewer instructions, matched baselines, contamination checks and a
preregistered evaluation procedure. No evaluation of actual model
explanations or generalization performance was performed here.
