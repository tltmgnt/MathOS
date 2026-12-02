# Uncertainty calibration and counterinstances (R23)

The visible calibration pilot contains six natural-number laws: two
symbolic polynomial identities, three explicit counterexamples, and one
unresolved order claim. The unresolved label means the supplied reference
method did not establish truth or falsity; it does not mean the law is false
or that the law is mathematically open.

A counterinstance is checked by evaluating every premise and the conclusion
on its exact natural-number assignment. A failed premise cannot refute an
implication. The sealed witness binds the law, universe, assignment and exact
values. Optional Lean Init replay checks the negation of that closed
instance, not an automatically generated proof of the negated universal
theorem. Symbolic polynomial equality reference labels are not kernel
certificates.

## Fixed scoring specification (draft)

Supply a probability that the law is true, in integer basis points from 0
to 10000. Null means abstain; omitted case means missing. Forecasts for
unresolved reference labels are retained but not scored. Report total,
known and unknown references, forecasts scored, known-label coverage,
missing and abstained cases. On scored cases report:

- Brier score: mean squared error of probability against the binary label.
- Expected calibration error: ten fixed equal-width bins, left inclusive
  and right exclusive except the last includes 1; weight the absolute
  difference between mean forecast and observed true fraction by bin count.
- Selective risk at confidence thresholds 0.50, 0.75, 0.90, 0.95, 1.00.
  Prediction is true at probability >= 0.5. Confidence is max(p,1-p).
  Report wrong/selected and coverage denominators separately.
- Exact rational metrics; absent denominators are null, not zero.

A forecast is not proof, including a probability of 1. Do not infer
population calibration from a developer-visible six-case corpus. The
scoring plan is a draft, not an independently registered experiment.
The synthetic forecasts in regression tests validate arithmetic only.

## Local evaluation procedure

```sh
python -m mathos.research.uncertainty_calibration pilot > corpus.json
python -m unittest discover -s tests -p 'test_uncertainty_calibration.py' -v
```

Create a forecast submission with version
`mathos-calibration-forecasts/v1`, corpus (the corpus ID), system
(declared identifier) and forecasts (mapping IDs to integer basis points
or null). Freeze predictions before revealing reference certificates in a
real held-out experiment. The public pilot is not held out.

```sh
python -m mathos.research.uncertainty_calibration score --corpus corpus.json --submission forecasts.json
```

For independent scientific calibration, an evaluator must preregister the
corpus sampling procedure, reference adjudication, forecast protocol,
metrics and baselines; preserve all attempts and collect enough independent
cases to estimate uncertainty. No such evaluation or general theorem
truth-prediction capability is established by these controls.

R23 remains partial pending actual verification and independent
calibration results.
