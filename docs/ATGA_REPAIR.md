# ATGA-R 01–03: TopoRepair integration

The bridge reuses MathOS interface TGA and the independently maintained
TopoRepair-Universal offline impact planner. It does not vendor TopoRepair,
call live models, run gate scripts, write target patches, or authorize release.

## Reproduce

From the MathOS repository root, use a separate local checkout:

```sh
git clone https://github.com/tltmgnt/TopoRepair-Universal.git /path/to/reviewed-tru
git -C /path/to/reviewed-tru checkout --detach 65d04ec12495374a79572614496fec4020a3a27e
python -m mathos.research.atga_repair /path/to/reviewed-tru --target accessible_entry > atga-plan.json
python -m mathos.research.atga_repair /path/to/reviewed-tru --target accessible_entry --verify atga-plan.json
ATGA_TRU_CHECKOUT=/path/to/reviewed-tru python -m unittest discover -s tests -p test_atga_repair.py -v
```

The planner checks the checkout HEAD and exact Git blob fingerprint of
toporepair.py, then runs a copied pinned module with isolated Python import
settings in a temporary directory. This is not a hostile-code sandbox or
an authenticated upstream release signature. Use a trusted Git/Python runtime
and independently reviewed upstream revision. No other TopoRepair modules
are executed. The response digest, complete affected-node set and dependency
ordering are checked against an independent finite fixed-point computation.

Each TGA minimal completion set is expanded to include its transitive
scheduling prerequisites. Score = sum of configured nonnegative integer
gate costs + risk_weight * number of distinct affected gates. The defaults
are unit costs and unit weight. Costs are estimates; the impact count is not
a probability or empirically calibrated risk score. Supply an exact JSON map
of all ten gates with --costs, and the same map and --risk-weight when
replaying. The score ranks modeled completion routes, not arbitrary plans.

The current accessible_entry voice route acquires notation through the tutor
scheduling prerequisite. This exposes the discrepancy between the acceptance
route and implementation scheduling, without silently changing the TGA model.

## Handoff

Each selected task names a source observation, prerequisite list, acceptance
criteria and advisory status. All ten gates remain open, so only root tasks
are review-ready. These criteria are specifications, not executable verifiers.
A maintainer must review task scope, create a bounded repair plan against exact
source digests, and independently review the plan and validation scripts.
TopoRepair's repair.py supports an explicitly approved single literal
replacement with baseline regression and three candidate gates. It cannot
create arbitrary features from this task list. Do not execute repairs while
upstream release disposition is HOLD or sandbox acceptance is missing.
Do not bypass the isolation backend; it has no unsandboxed fallback in
required mode. No gate may close merely because a repair report has a digest
or because model advisers agree.

The next stages require a separately approved implementation agent,
gate-specific reproducible acceptance verifiers, independently trusted source
and runner provenance, evidence persistence and revocation, and a dashboard.
Recompute the TGA model only after validated acceptance evidence can be bound
to the exact reviewed source and scope. This bridge deliberately does not
invent that evidence. No repository automatically edits itself or deploys.
