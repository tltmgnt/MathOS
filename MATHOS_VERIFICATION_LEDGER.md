# MATHOS verification ledger — 2026-11-29

Status: first assurance pass; NOT a release approval, external peer review, or full formal refinement.

## Immutable baseline and reproducibility

- Observed main: c1bac82b311f9e082771335f0ef4ebaa11fe44d3.
- PR #505 merge d00b17f2b224788a9c0825652a4cd4756a0da591 is an ancestor of main (2 commits ahead, 0 behind).
- Assurance branch: assurance/formal-verification-20261129, created at observed main. No production implementation changes.
- Rank source blob: ae532280cd1ff85170436ccb7317a03970ae4689. Lean rank source blob: 1d51942dc025a9820aa6d9443302a7bf763abb5f.
- Lean toolchain required: leanprover/lean4:v4.14.0. Mathlib revision: 4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84. Repository CI Python 3.11; local isolated Python 3.13.5 (not the full CI environment).
- Local git clone failed DNS; Lean/lake/elan unavailable. GitHub connector provided exact files and PR/job metadata. No independent pinned kernel run, full repository test run, or externally attested runner.
- Initial branch create transport error; verified branch absent, retry succeeded.
- Local source snapshot matched Git blob via git hash-object. New four-test suite independently checked 689 binary matrices (all 0..3 x 0..3), dense multiplication and image enumeration; single-bit mutations of all 2x2 generated certificates; malformed types/shapes and substituted inputs; weakened witness counterexamples. Four tests passed, no false acceptances found within tested cases. Runtime ~0.032s, not a comparative benchmark.
- Tests committed a83f6bb1603754034c3de36c1a8e84459f7e5149. Candidate Lean image/coordinate lemmas committed 462bd2aa498a546ebd2cd379ba15a8d4cdd79a8d, reverse inclusion associativity corrected in 18d979f86cd634d35623bb2c79e42eb96989c139; not compiled. Candidate exact named proposition substitution and forbidden-axiom/ sorryAx rejection suite committed 44a5464747757bb092344d150479f45904991180; not executed.

## Claim status vocabulary

Conjectured = no proof; computationally supported = computational observations without sufficient exhaustive or formal coverage; finite-instance verified = exact replay for the stated finite input; formally verified = kernel checked exact proposition under specified axiom/profile; semantically reviewed = explicit examination of mathematical meaning, not a kernel or external-review substitute; independently validated = separately reproduced evidence within the specified scope, or genuinely external review where required. These dimensions need not be mutually exclusive. No independent human referee endorsement asserted.

## Proof obligations and failure register

| ID | Scope | Finding / status | Required closure | Route |
|---|---|---|---|---|
| FV-01 | Rank | Mathematical implication A=BC, LB=I, CR=I => rank(A)=r semantically reviewed; Lean sound/recover establish equations and LA=C, AR=B only | General Lean image, injectivity, finrank equality for all dimensions incl zero; exact reference type; replay | Tab 1 |
| FV-02 | Translation | Python uses bounded nonnegative integer column masks and renderer enumerates set bits; no general refinement proof of decode/multiply/identity/shape/acceptance | Formal denotation, prove entry correspondence, parser rejection and verifier refinement; immutable snapshot/digest binding of input, packet and proposition | Tab 1 |
| FV-03 | Axioms | Rank bridge checks return code, not explicit transitive axiom policy. Chain/Smith/exactness sources also lack named axiom reports. Exact per-theorem dependencies UNKNOWN, not zero. | Append exact named type witnesses and #print axioms; enforce declared policy, negative controls with sorry/unauthorized axiom, fail closed; archive outputs | Tabs 1/3 |
| FV-04 | Categorical fidelity | Fixed reviewed UMIR schemas: Type/dependent-hom constructions, conditional abstract triangles/interchange, explicit universe numerals. Exact graph comparison in higher_coherence.proof; no automatic semantic equivalence to bundled Mathlib structures. | Separately authored reference propositions incl guards; graph/quantifier/binder substitution controls; prove bridges to category/functor/adjunction/monad structures at appropriate universes | Tab 1 |
| FV-05 | Memory admission | Source review: hash of body/graph/recipe/dependencies, quarantine, profile matching, dependency-first fresh replay, exact claim match and atomic insertion. Composition rejects missing/extra/out-of-order records. Trusted adapter and its executable/cache remain trust boundaries. | Exercise stale evidence, modified record/digest, missing/cyclic/cross-profile/quarantined dependency, substituted claim, false status, malformed axiom output; actual pinned kernel controls; verify no admission on error | Tabs 1/3 |
| FV-06 | Toolchain | Adapter checks Git HEAD, tracked clean state, toolchain, Lean version and manifest hash before/after, strips LEAN_PATH/LEAN_SRC_PATH; explicitly trusts checkout and built dependencies. Untracked/cache/binary provenance not independently attested | Fresh hermetic pinned replay, lock dependencies and executable/build hashes; no caller-controlled trusted PATH/cache; evidence bound to exact source and profile | Tab 3 |
| FV-07 | Chain | #507 checks invertible basis and projection identities in Python; Lean check proves cycle split and boundary invariance only | Formal quotient equivalence and dimension formula; independent chain oracle, degenerate/invalid chain tests; bridge complete packet and coordinate lifts | Tab 1 |
| FV-08 | Smith | #509 Lean check only tests UAV=S and two-sided inverses, transport/kernel equivalence. Does not assert diagonal or divisibility. Counterexample to broader interpretation: A=S=[[1,1],[0,1]], U=Ui=V=Vi=I satisfies equations, S is not Smith diagonal. | Formal diagonal/divisibility/positive invariants, primitive kernel coordinates, quotient/free/torsion classification, parser refinement | Tab 1 |
| FV-09 | Relative | #511 local check AD=0 and DU+SA=I proves ker A = im D; Python verifies maps, connecting descent and exactness for finite coordinate pairs. Not general LES theorem | Prove map meaning, descent, exactness at all terms, general subcomplex/quotient bridge; independent finite oracle | Tab 1 |
| FV-10 | Simplicial/topology | #496/#498/#499/#500/#502 computational certificates; no blanket Lean homology/cohomology/Steenrod theorem | Orientation/chain, basis, induced map, cup descent, naturality, Steenrod and persistence correctness; external oracle and adversarial finite cases | Tab 1 |
| FV-11 | Integration | All checked topology merge commits outside main ancestry; #511 open. PR CI green does not establish main release CI or content reconciliation | Integrate additive changes in dependency order; compare source and all required checks, run fresh pinned CI on actual merge candidate/main SHA; no overwriting Tab 1 | Tab 3 |
| FV-12 | Benchmarks/novelty | No externally observed real pinned prover, native benchmark mapping review, held-out resource-controlled comparisons or independent scientific review in this pass | Existing competitive gates, frozen external mapping, pinned proof replay, equal budget and complete denominator, independent evaluation | Tabs 1/3 |

No mathematical counterexample to the complete rank certificate was found in the finite suite. The weakened theorem (factorization alone, or with either split missing) is false already for 1x1 A=0 with a nominal rank of 1; both negative controls rejected. Smith counterexample above is a logical scope control, not an allegation that Python verify_basis accepts it. No stale-evidence, dependency-chain, categorical substitution, or imported axiom injection execution performed this pass; those checks are OPEN, not marked passed.

## Categorical source review

#486 equalizer, pullback, dependent section limits, quotient colimits, currying and conditional Yoneda: standard Type constructions, not installed arbitrary category instances. #489 natural currying, product/exponential unit/counit, reader/product comonad laws, conditional triangles: hypotheses explicit. #493 local Kleisli/free algebra, conditional algebra morphism laws, state monad, local interchange, product coherence: no general 2-category coherence or general adjunction-induced monad theorem. Explicit universe numerals are not genuine universe polymorphism. Fixed reviewed schemas may quantify over arbitrary/infinite types; not merely finite examples, but do not imply unrestricted theorem discovery. Exact graph binding is positive source evidence, not an independent review of every elaborated theorem.

Mathlib adapter allowlist: propext, Classical.choice, Quot.sound (lean_first.py); actual transitive lists per categorical theorem not extracted in this pass. TECT-X typed-argument gate uses separate formal reference and zero axioms for its Init scope; do not silently impose or transfer that policy to Mathlib. TGA GAP.LANGUAGE_TO_FORMAL_REFERENCE, GAP.AUTHORED_PROOF_ROUTE_SUFFICIENCY, GAP.EXTERNAL_REPRODUCTION remain unresolved for these claims.

## Topology prerequisite / CI ledger

All listed workflow runs returned completed success for the specified PR heads, and first page of pinned jobs returned success. These are repository CI observations, not independent proof replay. Merge status refers to PR target, not main.

| PR | Head SHA | Pinned workflow run | All observed PR runs | Pinned jobs |
|---|---|---|---|---|
| #505 | 03c4b5824cc6fa5893adf3da6d91cbab116195da | 46333430448 | 14/14 | 19/19 |
| #495 | e87474b8342eb807da1247bfec0c912a14ab51a9 | 46332941664 | 7/7 | 16/16 |
| #496 | ffb83d5d454fd3f6cd61cb87df3c4130b24b2f86 | 46333651921 | 7/7 | 17/17 |
| #498 | df38fe4bf3a5d9c176cbe3d6f63101125acdd696 | 46333865265 | 7/7 | 17/17 |
| #499 | 3f990756e6dfed89a6b5dfccf3b179ff757f5eba | 46342351919 | 9/9 | 19/19 |
| #500 | e2251d44bd6efa3934ed22d08163c004c1bab77d | 46333902388 | 7/7 | 17/17 |
| #502 | 5174401316b6af415cf3aecca1caa5976056475c | 46333912335 | 7/7 | 17/17 |
| #507 | 8b716253022b241caf6085f2c60ae5b93ce4f8ce | 46334499745 | 9/9 | 19/19 |
| #509 | 71d98a62f25a30fd8ebcf639a59cd12861a47397 | 46334966826 | 9/9 | 19/19 |
| #511 | c962df88f043ffc03765d812f74ca74cb36dc6ac | 46335355812 | 9/9 | 19/19 |

Job steps explicitly observed: #505 141568237682 rank replay; #507 141571607401 rank + split chain replay; #511 141574339295 rank + split chain + relative replay; #509 141573073948 integer matrix transport replay. All successful; no logs/axiom transcripts retrieved. PR run API is PR-only, first page; release evidence requires exact main push/dispatch runs.

Declared topology stacks: #493 -> #495 -> #496 -> #498 -> #500 -> #502; #496 -> #499 -> #509 (latest #499 includes Smith refinement source); separate #505 -> #507 -> #511. Use actual current ancestry, not just original PR descriptions: #499 base SHA now 6a71d05e2b59dd393e788aa793e85f6a1c86201c (the #498 merge), #509 base 8bcdb883e6c81d64c772efec3c1957892a48d00f. All #495/#496/#498/#499/#500/#502/#507/#509 merge comparisons with main diverged. #511 remains open. #507 files absent at pinned main. Suggested integration: split chain first; relative stack after its parent; then local homological foundation/simplicial/map stack and Smith/cohomology branches with collision checks; don't bypass prerequisites.

## Existing competitive gate status

Use docs/portfolio/COMPETITIVE_GAPS.md, not invented scores. No new gate closure established here. inventory/proof_replay require actual evidence bundle; live_provider/competitive_results require real observed model and controlled held-out trials. semantic_refinement remains open for audited paths. consolidation requires fixed selected PRs and exact main push/dispatch CI via release_evidence, which was not run. distributed/hosted/security/independent_review not evaluated; do not infer pass/fail. The formal gate is scoped; a green PR alone cannot close consolidation.

Reproduction (on trusted disposable runner, at exact assurance commit):

    python -m unittest discover -s tests -p test_assurance_rank.py -v
    python -m unittest discover -s tests -p test_rank_factorization.py -v
    # With MATHOS_MATHLIB_ROOT set, require all three kernel assurance tests (no skips):
    python -m unittest discover -s tests -p test_assurance_rank_kernel.py -v
    # Set MATHOS_MATHLIB_ROOT to verified Mathlib checkout, then rerun rank tests.
    # From that checkout:
    lake env lean -DwarningAsError=true /absolute/path/to/MathOS/formal/assurance/RankRefinement.lean
    # Enforce audited axiom allowlist and exact reference propositions before admitting candidate lemmas.
    python -m mathos.research.competitive_gaps --output gap-report.json
    python -m mathos.research.competitive_gaps --verify gap-report.json
    python -m mathos.research.release_evidence c1bac82b311f9e082771335f0ef4ebaa11fe44d3

Also run existing TECT-X typed-argument gate and adversarial dependency/evidence suites, with their pinned profiles. No gate report generated here because full checkout/toolchain unavailable.

## Novelty and publication

The mathematical constructions are classical; compare Emily Riehl, Category Theory in Context (2016), and Allen Hatcher, Algebraic Topology (2002), including homology, cup products, Bockstein and Steenrod operations. No mathematical-literature novelty established; potential software/assurance methodology contribution requires systematic related-work search, native benchmark comparisons, reproducibility and independent human review. No publication claim of general formal verification, breakthrough, or external validation.

Scope limit: targeted categorical/rank/topology PRs and selected source paths inspected, not exhaustive audit of all MathOS mathematical/physics PRs or TECT-X infrastructure. Further audit is required. No product-wide assurance or mathematical defect closure claimed.

## Handoff

- Tab 1 mathematical obligations: https://github.com/tltmgnt/MathOS/issues/523
- Tab 3 integration and evidence obligations: https://github.com/tltmgnt/MathOS/issues/524

Issues are repository handoffs; no direct access to other chat tabs and no assertion of their receipt or resolution.

## Phase II — theorem memory and recursive proof-gap assurance

Observed main db506fd501f1d670b9dbf0710b3e46b24fd9c699; previous assurance head 5034d98b09b26f1df568c50feb5548380bec3e5e. Seven relevant source blobs match main and assurance: theorem_memory ead8e759fc03d9082e138eeec1278bb96e3a77b8; general_theorem 8de4aefde1256e371ef77ddab792d75579efe7b4; mathlib_adapter ff1e60f4b0215dd8c9e0ed3e951fe4fab0007c49; universal_ir bce644d24412ddac6f048678151b5f9b8a089b83; lean_first 31154791110c5cddb7bc5602aae3881274fb2e25; kernel_composition 0b5857a066165e9a5d08161775aa9b9af6b05f1c; kernel_higher_coherence 93277c4b103eacccf8d394d9e6952af8e22598d1. First five reconstructed locally from connector content and verified independently with git hash-object. Full repo clone still blocked by DNS; no Lean installed. No production DB used.

### Executed controls

New tests/test_assurance_memory.py commit 7dd5a5fd16129086fe3ee648c60d075e4ac0297f, blob 0dde00be16d0d2bdded2eb08b60d1258ace7e723 matches executed local copy. Six methods: five passed, one real-Lean test skipped (0.012s; not a performance benchmark). Actual Python storage/validation execution with mocked kernel verdicts; no formal proofs claimed. Stale dependency unavailable/deferred/rejected blocks transitive replay, exact reuse and new admission; atomic rollback leaves record/feature/edge counts unchanged. Deleted reverse index does not bypass quarantine. Missing and mutated dependency records rejected. Wrong claim ID, goal and profile rejected; cross-profile composition rejected. Axiom-output parser rejected missing report, wrong name, sorryAx, custom, duplicate and last disallowed report; allowed list sorted. Cyclic traversal injection and actual kernel hidden assumptions remain unexecuted. FV-05 partially addressed, not closed.

Diagnostic assurance/memory_boundary_probe.py commit 03f343744c0074962756c7227b1e939f4e69f79d, blob b88d00dfbacc9f8f5818d2476def01b354a3b67c matches executed local copy. Observed:
    UNTRUSTED_EXECUTABLE kernel_checked kernel_checked
    IN_FLIGHT_QUARANTINE kernel_checked
    SUBSEQUENT_REPLAY quarantined theorem record

FV-13 (Tab 3, extends FV-06): deliberately replacing the trusted Init executable with a local simulator that prints matching version and axiom output allowed False to be admitted and replayed. This is a demonstrated trust-boundary limitation, not an attack on Lean or a bypass under the documented trusted executable assumption; no deployed service exposure established. Require attested executable/build/import provenance, controlled paths, sandboxed trusted runner, independent replay and evidence identity. No claim that hashes of attacker-controlled artifacts alone establish trust.

FV-14 (Tab 3 / Tab 1 agenda interface): deterministic one-writer/one-reader diagnostic with a simulated kernel revoked a dependency during replay; in-flight reader returned successful evidence, next read rejected. This shows an in-flight freshness boundary, not a logically false theorem or demonstrated failure of atomic admission. Define snapshot/linearization semantics and revalidation for exported evidence; avoid treating status as perpetual. Test concurrency against real kernel before deployment. A transactional recheck can establish a snapshot, not guarantee absence of revocation after return.

### PR #522 — recursive finite AND/OR planning

Head a25d481173f79d2546a777b790790a26c8d23d6e, merged into main e2b3eedfb7591202ade2c807f4493c010c54ce9b per PR metadata. Observed 15/15 successful PR workflows; recursive TGA run 46351627526, job 141626264066, Python tests and Lean 4.14.0 execution steps successful. No independent kernel replay or explicit axiom transcript (workflow runs lean file, no named axiom audit). Source reviewed, not independently executed this pass.

FV-15 (Tab 1): REC-F1 soundness by induction is semantically reviewed: if P contains seed and is closed under authored rules, every finite-round Grounded derivation lies in P. This is an abstract closure lemma, not certification of authored implications, antichain correspondence, finite stabilization, or Python. The abstract antichain argument is mathematically plausible: upward closure converts OR to union and AND to intersection; bottom initialization excludes unsupported cyclic derivations. Need explicit round-by-round refinement, finite fixed point/leastness and minimality proofs (REC-F2–F4), plus exact named axiom audit (REC-F1). No counterexample to abstract theorem identified.

FV-16 (Tab 1/3): REC-F5 agenda integration must not equate caller-declared established_external with a trusted theorem. Current recursive planner explicitly labels output NOT_CERTIFIED, and accepts externally established states as model inputs. Model-level ROUTE_CLOSED is not theorem admission. The typed Claim route schema is annotation-only; recursive validation iterates routes/dependencies without explicit tuple/type validation; a malformed string route could be interpreted as single-character dependencies if they exist. Static finding, not independently executed, and current API is an authored model rather than an untrusted ingress. Require strict data normalization, exact proposition/profile binding, fresh replay and quarantine-aware snapshot before constructing established leaves, and negative controls for stale evidence and malformed routes. No changes to #522 or main.

Reproduce from full repository checkout:
    python -m unittest discover -s tests -p test_assurance_memory.py -v
    python -m assurance.memory_boundary_probe
    MATHOS_TEST_LEAN=1 python -m unittest discover -s tests -p test_assurance_memory.py -v
The third command requires the actual trusted Lean 4.14.0 toolchain. Do not use the diagnostic simulator as evidence. Existing competitive gate statuses unchanged; no independent review or semantic_refinement closure.

## Phase III — split-chain quotient and relative exact-sequence assurance

Observed main e2b3eedfb7591202ade2c807f4493c010c54ce9b; assurance baseline 2cbcc94ce342c7cae6512f5b83dfb775e199d5c8. PR #507 head 8b716253022b241caf6085f2c60ae5b93ce4f8ce; merge c4a0ac44a65e2ea047dc681f71b40bd4f2b79bd3. PR #511 head c962df88f043ffc03765d812f74ca74cb36dc6ac now merged to feat/split-chain-certificates at b2a54d35d52e10bbf46df11c903727fba5cdf7bf. Both merge commits diverge from observed main (main ahead 11, behind 2 and 3 respectively; common base 03c4b5824cc6fa5893adf3da6d91cbab116195da). Feature merge is not main integration. Earlier exact-head pinned CI evidence remains recorded above; not fresh integrated main evidence.

### Executed independent finite oracle

Exact source recovered from connector content, independently hash-verified via git hash-object:
- rank_factorization.py ae532280cd1ff85170436ccb7317a03970ae4689 (#507).
- split_chain_certificates.py f5d54309335a53eebc5ee776dc359d34961bba67 (#507).
- relative_exact_sequences.py 7725eac4af86602059bcceacadc695d2f1634514 (#511).
- original formal/ChainSplit.lean blob d4116bfd3f1da67eee49d32c8779400bcbdc3b87 (connector identity; not locally executed).
- Independent assurance/test_assurance_homology.py commit fe2c7a7d4e9b3feefcefab735fcd2c82e94097a6, blob a9cefe27cf408852ffea26198f15920f2e689f5f matches executed local copy.

4/4 methods passed (7.266s isolated Python execution, not benchmark). Local matrix dimensions m,n,p each 0..2: 207 valid chains, 292 invalid rejected; 1,467 ordered cycle-pair comparisons, including coordinate equality iff same boundary coset, additive coordinates, exhaustive coverage, boundary lifts and rejection of noncycles. Three-degree dimension (2,2,2): 58 valid chain complexes, all 64 coordinate-subset triples each; 1,972 valid pairs, 1,740 invalid rejected; 43,444 map representative comparisons (inclusion, quotient, connecting; representative independence checked over all enumerated source representatives); 17,748 exact terms checked by direct image/kernel enumeration. Independent oracle works in ambient vector space: relative cycles are x with dx in subspace, relative boundary equivalence is mod subspace plus ambient boundaries. No MathOS rank/pivot/projection routines used by oracle. Tests include same-rank/different-input packet rejection, singular/malformed basis, incorrect connecting coordinates/lifts, missing exactness term, zero and empty complexes, accepted alternative legitimate basis. Finite-instance evidence only. No false acceptance found against the independent oracle in this bounded domain. Resource exhaustion, wider shapes, arbitrary subspaces and integral torsion are outside this run.

### FV-17 — strict weakness of original formal core (confirmed counterexample; Tab 1)

For A=[0,1], D=[1;0], E=[1,1;0,0], F=[0,1;0,0], G=[0,0;0,1], U=[1,1], S=[0;1] over GF(2), all eight ChainSplit.check equations hold: AD=0, E+F+G=I, E=DU, G=SA, ED=D, FD=0, AE=0, AF=0. Independently executed dense arithmetic confirms F²=0 != F and dim im F=1 although ker A=im D and homology dimension=0. Thus full ambient projection/idempotence and unrestricted image identification with homology do not follow from the core. This is not a counterexample to existing cycle_split/boundary_invariance theorems or to the stronger Python verifier (which requires all nine pairwise orthogonality/idempotence identities). Do not promote the core to full packet verification. Either formally refine the stronger predicate or restrict the conclusion to cycles/fixed cycles.

### FV-18 — quotient semantics (candidate refinement; Tab 1)

Mathematical argument: on cycles x,y, x=D U x+Fx, y=D U y+Fy. Then Fx=Fy iff x-y in im D; forward use z=Ux-Uy, reverse FD=0. Also AF=0 and applying F to the cycle decomposition gives F²x=Fx for cycles. Hence F restricted to cycles has fibers precisely boundary cosets, and its fixed cycles provide unique representatives. For the full Python orthogonal splitting, the chosen H basis identifies the quotient with GF(2)^h; proving the bundled linear equivalence, finite dimension and complete Python decoder/acceptance semantics remains open.

New candidate formal/assurance/ChainQuotient.lean initial commit 5b3047b8dc977b68969738aa4f5f913466d7b30d; corrected explicit subtype proof witness fe50791c06459de0ca5375b6005ea1c68c083b89 (blob 563304244b877f0431317ac8776f242d9443928c). Includes cycle_fiber, fixed_on_cycles, quotientEquiv (type equivalence, not bundled linear isomorphism), explicit finite countermodel, named axiom print commands. Not compiled: no local Lean/Lake/Elan, clone still DNS-blocked. Candidate assurance/test_assurance_chain_kernel.py commit 585edaa396ad7fac7f1bfe9c4e3cb8034f1fff4f: exact original core blob, named checker-to-quotient references, countermodel evaluated with actual checker, transitive allowlist audit and substituted-proposition rejection. Not executed; don't claim kernel status.

### FV-19 — basis-bound evidence and relative map fidelity (Tab 1/3)

Independent control: for zero differential on GF(2)^2, identity basis and swapped basis both valid, but vector e1 has different coordinate masks. This is expected, not a mathematical defect. Exported coordinate vectors/arrows must be bound to exact input and source/target basis certificates; stale coordinate reuse without those bindings is unsound. Existing relative verifier binds witnesses to specific bases; no false acceptance observed. Require canonical evidence envelope and independent semantic translation to Mathlib homology objects, connecting-map descent, linearity and full exactness. Existing local Lean exactness theorem is not the full LES or Python refinement.

### New PR awareness (metadata review only)

#526 head de2185e7eccfd20cfdcc54e5095e259934949720 (replay-safe agenda), #527 cc60e2ce39e555cbdf6e41e576f17c471e336ca4 (scheduling), #529 8dd7d9470d5cb42e06d23871e5fff974e0a5c71f (closure and residual algebra), #531 41fd3921e6aedbc7d441b11276a4229f80231916 (finite stabilization), #530 4dd6b34dac2165b9d0366752db379041b1a90a68 (bounded local replay plans) all open as observed. #526/#530 address portions of FV-14/FV-16 by proposed snapshots; #529/#531 extend REC-F2–F4. No acceptance or independent verification of these new branches in Phase III; exact-head source/CI review outstanding. Existing release gates unchanged.

### Reproduction and isolation

Use a separate checkout of #511 exact head (c962df88f043ffc03765d812f74ca74cb36dc6ac) and the assurance branch; no topology files copied into main or assurance production modules. From the topology checkout:
    python -m unittest discover -s "$ASSURANCE_ROOT/assurance" -p test_assurance_homology.py -v
For kernel bridge from assurance checkout with trusted pinned Mathlib and exact chain source:
    MATHOS_CHAIN_ROOT="$CHAIN_ROOT" MATHOS_MATHLIB_ROOT="$MATHLIB_ROOT" python -m unittest discover -s assurance -p test_assurance_chain_kernel.py -v
Require actual non-skipped kernel tests; candidate references are not proof evidence until replay. No independent human review, external benchmark or new competitive gate closure.

## Phase IV — recursive fixed-point, antichain and agenda assurance

Observed main e2b3eedfb7591202ade2c807f4493c010c54ce9b; assurance base 969f07cd1e699ae38db08712fc9ba5611aad1aba. All of #526/#527/#529/#531 remain open in prerequisite order, and #530 is an independent main-based replay infrastructure PR. Head identities:
- #526 de2185e7eccfd20cfdcc54e5095e259934949720; recursive workflow 46352636972 success; 6 of 7 observed workflows succeeded. Verified lemma memory and reference RUP run 46352636975 failed in pinned Lean installation (job 141629415607), subsequent kernel replay steps skipped; no root-cause logs or mathematical failure inferred.
- #527 cc60e2ce39e555cbdf6e41e576f17c471e336ca4; recursive run 46353137725 success; 6 of 7 passed, pinned Mathlib workflow 46353137737 in progress at observation.
- #529 8dd7d9470d5cb42e06d23871e5fff974e0a5c71f; recursive run 46353907033 success, 10 of 10 observed passed.
- #531 41fd3921e6aedbc7d441b11276a4229f80231916; recursive run 46355373267 job 141638108744 success, 10 of 10 observed passed. Python, pinned Lean 4.14.0, axiom audit, residual algebra, agenda snapshot and scheduler/adaptive steps all successful. Actual named axiom output not independently obtained.
- #530 4dd6b34dac2165b9d0366752db379041b1a90a68; 15 of 15 observed workflows passed, faculty run 46353933346 and competitive-gates run 46353933386. Metadata/CI only, not independent source/security acceptance.

### Independent finite oracle executed

Recovered exact #531 Python source files from connector and independently verified Git blobs:
- recursive_gaps.py b66bdfa6f995cba2569b6461ebc1ebfdd83fb308
- completion_algebra.py 6a7ac28bf55863977f013408338a42bed75ab1a5
- tga_engine.py 80acc462fc36de0cf2b8beeb98fffd7b34e5bf50

assurance/test_assurance_recursive.py commit 1ac156c49c3d65abf7d6ea22242933698402d1d7, local and remote blob 45d8ff182800d86463719d47a626b025b74bafaa. Three test methods passed, 1.337 s in isolated local Python (not comparative performance evidence). Independent structural Claim fixture; not a full repo checkout. Fixed random seed 531, 1,200 graphs with three open leaves, one established leaf, 1–5 derived vertices and repeated/cyclic premise routes. All targets and eight assignments: 8,313 target families, 66,504 assignment/residual comparisons. Exact round count compared against cumulative Boolean closure on reachable vertices; minimal blockers checked by independent hitting-set enumeration. All 256 raw families over three leaves; 2,048 residual comparisons, blocker involution and conditional shortest-cost drop. Sharp chain of 80 derived vertices requires 81 iterations. Work, node, edge, frontier and retained budget negative controls on recursive planner, malformed residual input and missing disconnected dependency rejected. No disagreement on valid tested models. Finite-instance evidence, not proof of all graph inputs.

### FV-20 — malformed route iterator false modeled closure (confirmed; Tab 1)

assurance/recursive_boundary_probe.py commit e636194fe4d28da833652ab3a07c861aa3339ecd, local/remote blob d927a8e54c74c5d93cef55550b836449ac97abb8. Exact local diagnostic output:
    VALID BLOCKED [['a']]
    CONSUMED_ITERATOR ROUTE_CLOSED [[]] NOT_CERTIFIED
    STRING_ROUTE BLOCKED [['a', 'b']]
    BLOCKER_RETAINED_LIMIT [['a'], ['b']]

Runtime validation consumes a one-shot inner route iterator before evaluation, then treats it as the empty conjunction. A string route is also interpreted character by character. These are malformed inputs outside the annotated tuple-of-tuples contract; structural fixture is intentionally not the actual Claim class. The planner does not enforce that contract. Confirmed false modeled closure, not theorem admission bypass. Agenda adapter constructs tuples from validated lists, so no demonstrated exploit via that path. Require canonical immutable normalization/strict exact input validation before graph traversal, including nonempty stable routes, nonempty string IDs and whole-graph validation. Preserve distinction [] vs [[]], reject malformed inputs rather than silently close routes. Add regression controls after remediation. Do not count diagnostic assertions reproducing defects as passes of the desired security property.

### FV-21 — blocker limit semantics (confirmed; Tab 1/3)

minimal_blockers([['a','b']], limits=Limits(max_retained_sets=1)) returned two sets. Its max_frontier and work controls still apply; max_retained_sets is not enforced there, unlike recursive/residual operations. Mathematical result is correct; define whether retained-set budget applies to blocker routine and enforce/document accordingly. No hard-memory or wall-time guarantee claimed. Snapshot uses separate budget instances for completion and blockers; no shared end-to-end budget claimed.

### FV-22 — exact finite stabilization and replacement recurrence (Tab 1)

Semantically reviewed: each assignment starts at seed, cumulative finite closure grows by at least one new derived vertex in any productive round; a nonproductive round is fixed. If D reachable derived vertices cover every potentially changing vertex, all assignments stabilize by D. Antichain upward-closure uniqueness makes semantic equality imply exact family equality; synchronous solver may need final D+1 equality check. The #531 Lean source (blob 51cc2b995a49dcbbe849d2ff7ddf6c6686faa36f) proves abstract finite_stabilization with explicit outside-list stability hypothesis, grounded_unroll, covers_premises, covers_family_round, antichain_unique, bounded_family_semantics. #529 proves closure/leastness, pruning, join and residual coverage; shortest_drop is an abstract cost result with positive lower bound, not a finite-cardinality refinement or scheduler optimality theorem. Reviewed mathematical argument appears sound under explicit hypotheses. Python replacement keeps leaves fixed and derived init false, unlike general cumulative family recursion; bridge needs partition invariants. Concrete decoder, actual antichain insertion refinement, finite cardinality and resource semantics remain open (REC-F2–F4 not closed).

New formal/assurance/RecursiveReplacement.lean commit fa93e435dc8bbd653d4cb20aa498885679905b1b, blob b2b53410c50ef7ab6383bfd301b517710e98035a. Candidate replacement_grounded and replacement_complete explicitly assume seed only on leaves, no rule headed by a leaf, list covers nonleaves. Not compiled. assurance/test_assurance_recursive_kernel.py commit 9bac23f5dacc7ee4cba9783d8a97a1096231fae1, blob 8f7ea6f757b0056b7bedb0a77b5221fc36a46491. Exact original source identity, separately written reference type, substituted negated conclusion negative control, named transitive axiom parser/allowlist for 21 original and 3 new/reference declarations. Not executed (local Lean unavailable, direct GitHub clone DNS blocked). #531 workflow prints 17 named theorem reports and rejects sorryAx via grep; does not enforce complete named reports and existing approved-axiom allowlist. Exact transitive axiom sets UNKNOWN in this pass. Passing workflow not independent kernel replay.

### FV-23 — agenda snapshot and scheduler acceptance boundary (source review; Tab 1/3)

Reviewed discovery_gaps.py blob 3a27ba7d921965adbb392bf60aa9f2b212c67e75, omega_scheduling.py b26f14ebf4a85326964cc729e9f2c2756a791f89, proof_discovery.py 2690281fe5e96127c088a6d8b9a09e59c217a330. Positive: ProofDiscovery shares memory.db; snapshot BEGIN/rollback read transaction covers stored agenda and theorem records, validates graph/route identities, rejects unusable/mismatched proof pointers, verifies exact exportable proof terms, and keeps root proof status distinct from modeled route closure. Logical constructors and retained implication shapes checked. Scheduler uses internally generated snapshot and existing admit/compose path, no modeled status promotion. These are source findings and repository CI evidence, not independent lifecycle execution. Snapshot consistency is point-in-time, not current post-return freshness; actual execution must replay again, and trust model remains single-writer and trusted backend. max_replays counts distinct top-level replay calls, not transitive proof work; root-pointer replay bypasses that snapshot cap by design. Conditional fairness depends on advancing progress and stable eligibility; repeated deferred oldest action can leave progress unchanged, so no unconditional liveness. Stale non-null pointers can require explicit refresh; not automatically proof search recovery. Audit with concurrent revocation, corrupted pointers and actual pinned Lean before deployment; do not claim FV-13/14 closed. #530 independent receipt runner source audit outstanding.

### Reproduction / handoff scope

Separate exact #531 checkout and assurance checkout. From #531 checkout:
    python -m unittest discover -s "$ASSURANCE_ROOT/assurance" -p test_assurance_recursive.py -v
    PYTHONPATH=. python "$ASSURANCE_ROOT/assurance/recursive_boundary_probe.py"
From assurance checkout with trusted pinned Lean 4.14.0:
    RECURSIVE_GAP_ROOT="$RESEARCH_ROOT" MATHOS_TEST_LEAN=1 python -m unittest discover -s assurance -p test_assurance_recursive_kernel.py -v
Do not use skips as positive evidence. No production modules overwritten, no main merge, no gate closure or external human review. Local DNS and Lean blockers persist. Scope decision: focus on #526–#531 recursive stack, with #530 metadata only; broader new research, independent lifecycle replay and external benchmarking remain outstanding.

## Phase V — symbolic categorical proposition fidelity

Observed main 3b42ca1d9dd052b19dcc5d7ed8a0a9554382017f (merge #525); assurance baseline 497ff25717d71a0ae34700b6e8edd5975e45ebc9. Six source identities identical on both snapshots: kernel_universal_structures.py 85bd9d72a5de2255d5b7904b9899890e8c081cde; kernel_type_adjunctions.py 9da64a85b28c8e7f1d1e3b1015f45d6d5b40f178; kernel_higher_coherence.py 93277c4b103eacccf8d394d9e6952af8e22598d1; universal_ir.py bce644d24412ddac6f048678151b5f9b8a089b83; mathlib_adapter.py ff1e60f4b0215dd8c9e0ed3e951fe4fab0007c49; kernel_composition.py 0b5857a066165e9a5d08161775aa9b9af6b05f1c. Reviewed all 20 generator definitions and three scope docs; not full persistent lab lifecycle audit. #486 head 0ea63c485dae7500dbb5e7a676c926a2e5e4f27a, #489 86fc63055af39bc98686e67ea86e3c2f295e76ad, #493 bfaa35e59673a27b763598ecacb31db0f24177f9; integrated #505 head 03c4b5824cc6fa5893adf3da6d91cbab116195da, merge d00b17f2b224788a9c0825652a4cd4756a0da591. #505 14/14 observed workflows successful; pinned workflow 46333430448 jobs universal-structure-replay 141568237727, type-adjunction-replay 141568237561, higher-coherence-replay 141568237557 and adjacent adjunction-theory-replay 141568237420 all successful at step level. Historical PR CI, not fresh integrated release or independent local kernel replay.

### FV-24 — essential guards (independent finite model evidence; Tab 1)

assurance/test_categorical_models.py commit f853f9c529f9fd0b612d9c6e2be936560a2a09ba, local and remote blob 20ea05778e804a1bd4c5ad5d387108423cf29de4. Actual Python 3/3 tests passed, 1.227s (not benchmark). Independent finite equations, not execution of MathOS categorical generators. Single-object two-element hom carriers, arbitrary binary operations satisfying exactly reviewed guards: 12 valid triangle data cases, both triangles hold; both naturality guard removals have counterexamples. Single-object Yoneda model: 28 valid data/element cases, unique expected extension; removal of each of hom left identity, identity preservation, composition preservation permits failure (observed three witnesses; test explicitly asserts two, prints all found). For example operation p*q=p, designated identity 0, both arrow actions identity, chosen y=0, any n with n(0)=0 is natural; uniqueness fails. Local interchange restricted to one-object endomorphism category of two-element type: 952 valid action/component cases, all pointwise equalities hold; removal of either composition preservation or beta naturality yields counterexample. These models are restricted tests, not full type-indexed family enumeration or kernel proof. No counterexample to original guarded propositions found. No claim that every independently enumerated restricted model extends to a full Type-indexed model. Retain guards and scope, no arbitrary 2-category inference.

### FV-25 — exact graph identity vs intended proposition (Tab 1/3)

assurance/test_umir_identity.py commit db92d4a4afb5097f2bb5030cb8918d7f5c885771, local/remote blob 552b1bb38286d643b59e1c5118c0f96d85334b9e. Actual 3/3 tests passed using exact previously recovered and git-hash-verified UMIR/Mathlib adapter (same source identities as main). Unreachable appended node leaves rendered goal unchanged but changes graph identity; alpha-renaming also changes identity; repeated binder labels render lexical shadowing, not globally unique variable IDs; deliberate capture mutation changes goal and identity. Free variables, Boolean universe numeral, forward reference and disallowed constant/command-shaped name rejected. Exact syntactic binding is intentionally conservative and is not semantic equivalence or proof of independent intended-statement fidelity.

New assurance/test_categorical_references.py initial commit 78875086d7193ccb021a99ccd05fb5fd018d2777, exact source pin update c22e30382991a084f445a962d51ae0d877dd578b (blob a9444f03ce1ef0cb8d4c96cdd6fa41a2e21b0318). Candidate software controls all 20 constructions at [0,1,2], substitutions of root, universe level and same-render altered graph; six independently written Lean reference propositions (equalizer, currying, Yoneda, abstract triangles, local interchange, state monad). Requires definitional equality of generated proposition to independently authored reference and actual proof inhabitation, with named allowlist audit and negated-reference rejection. Six source files pinned. This suite not executed locally (complete repository unavailable, no Lean); no claim actual 20-schema substitution or six-reference verification completed. Independent reference for other 14 schemas, broader level combinations and bundled Mathlib semantic bridges remain open. Existing exact graph proof function and dependency closure checks reviewed; local model results do not close FV-04.

### FV-26 — reader free-algebra universal mapping property (Tab 1)

Source _free verifies diagonal multiplication algebra unit/associativity and induced-map preservation, not existence/uniqueness of arbitrary algebra extension. This is a scope gap, not false statement; docs explicitly describe limited ingredients. Given reader T(A)=E→A, algebra a:T(C)→C with unit/multiplication laws and f:A→C, define g(t)=a(fun e=>f(t e)). Unit follows from algebra unit; morphism law from multiplication law applied to h mapped pointwise by f. Any other morphism k extending f is forced by applying its morphism law to h(e)(e')=t(e), which yields k(t)=a(fun e=>k(pure(t e)))=g(t). Valid for arbitrary types including empty E under algebra hypotheses. Candidate universe-polymorphic formal/assurance/ReaderFreeUniversal.lean commit 638df951e1e12f1929967ebdb1631d4a5a0298b5, blob ac1dda2f6380391b8161e200a2434326efa82ada, named axiom directive; uncompiled. Independent finite assurance/test_reader_free.py commit e10f6d1ab13dda5391dd399d61a4f542055cbf03, local/remote blob cad148e688ce402e082adcd6d0304a0311dbd843: 1/1 method passed, all two-element E,A,C, 2 valid algebra structures and all 4 base maps each, 8 unique extensions found by enumeration. No generator or Lean replay in this model test. Bundled Mathlib free-forgetful adjunction and algebra category laws remain separate.

### FV-27 — categorical scope and reusable witness refinement (Tab 1)

Universal constructions quantify arbitrary types at fixed explicit levels; dependent section/Sigma quotient arrow diagrams need no identity/composition for underlying cone equations, but not automatically a categorical functor or HasLimits/HasColimits instance. Currying existence of inverse maps and explicit canonical naturality are different propositions; Prop-level existential does not export executable witness data without a separate construction/refinement. Abstract triangles assume exactly needed inverses, two unit laws and naturality, not full category/functor laws. Reader/comonad independent examples; state is concrete product-exponential case. Local interchange requires P composition and beta naturality, not gamma naturality, R action or full horizontal/vertical functor-category coherence. Cartesian product pentagon/triangle are explicit rebracketing equations, not arbitrary monoidal coherence. Reviewed docs already state these restrictions. Do not promote stronger claims. Need universe-polymorphic declaration-level bridge, bundled Mathlib constructions and proof transport, exact reference audit for all 20, portable witness provenance. Standard mathematical results; novelty not established.

### Reproduction and limitations

From assurance checkout:
    python assurance/test_categorical_models.py -v
    python assurance/test_reader_free.py -v
    PYTHONPATH=. python assurance/test_umir_identity.py -v
    PYTHONPATH=. MATHOS_MATHLIB_ROOT="$MATHLIB_ROOT" python assurance/test_categorical_references.py -v
    (cd "$MATHLIB_ROOT" && lake env lean "$ASSURANCE_ROOT/formal/assurance/ReaderFreeUniversal.lean")
Require actual pinned Lean 4.14.0 / Mathlib revision, named axiom allowlist, non-skipped tests and independent reference review. Local clone DNS blocked and Lean absent; 7 local test methods passed (four finite-model tests and three actual renderer/contract tests), full generator execution, reference replay and exact per-declaration axiom lists outstanding. No production edits or main merge. No external human review, benchmark reproduction, or newly closed release gate. Scope decision: prioritize three categorical schema families; integral Smith, newer replay/security and other research stacks await separate audit.

## Phase VI — integral homology, Smith invariant factors and lattice quotient semantics

Observed main 43464bc995cfdf33ca88582bd1802c70b86895fe (merge #533); assurance baseline 6f749e18672e42b2cd6aa15986c9671358f8c069. PR #499 head 3f990756e6dfed89a6b5dfccf3b179ff757f5eba, feature merge de8a90ba19d87c245aae1ebf3f26cec773ead283; #509 head 71d98a62f25a30fd8ebcf639a59cd12861a47397, feature merge ddfbbf6b5a320bc6c9fd8cf43731aa20ca5173e5. Both feature merge commits diverge from observed main. Direct exact-main requests for exact_integral_homology.py, smith_basis_refinement.py and formal/SmithBasis.lean all returned 404; no main integration inferred. Historical #499 run 46342351919, #509 run 46334966826: each 9/9 observed workflows successful. #509 pinned jobs 141573073948 (Smith basis, Python verification plus pinned Lean transport/kernel-equivalence step), 141573074081 (integral homology Python replay) all steps successful. Not fresh main release evidence or independent local Lean replay.

### Actual independent replay

Recovered full exact #509 implementation files from GitHub connector, verified local git hash-object matches:
- mathos/memory/exact_integral_homology.py 78b6b257f72c050d4c5a5800953688a69c517938
- mathos/memory/smith_basis_refinement.py ab14ee6f37523765ac17876888d37dbe14fbe1d8
- formal/SmithBasis.lean 55c9c1306bac10ad4593ab5adbf57f90f515882b (connector source identity, not local Lean execution).

Local isolated namespace package used an explicit dependency fixture supplying only the exact simplicial _json helper (from blob 72b2ed32040abbdbd4000187e7cfd4a385c273e8), not the full simplicial implementation. No mocked arithmetic, Smith verifier, quotient verifier or coefficient routine. No simplicial or durable lab lifecycle testing in this pass. Local git ls-remote still DNS-failed, lean absent.

assurance/test_assurance_smith.py initial commit 37b29d0eac95f7011cf86d40c353dfbb3b70d3f9; exact integer cardinality update 2c27511fc7fbcd95d3e00c6baeb3fbf85fecbb66, local and committed blob ed872f08c910e7402a999bea45c037982bea45b3. Actual final run 4/4 methods passed, 1.569s (not a performance comparison):
- 945 matrix cases: all 625 integer 2x2 matrices with entries -2..2, plus 320 seeded rectangular cases of dimensions 0..3, entries -9..9 (includes repeated empty shapes). Both transcript and explicit basis verifiers checked against gcd of minors via independent Leibniz determinant formula.
- 164 valid local chain cases; 2,388 cycle reconstructions; 52,192 cycle-pair comparisons. Oracle uses determinantal divisors of D versus augmented [D | x-y], not Smith reduction, to decide lattice membership. All pairs of enumerated cycles with ambient dimension <=2, selected pairs for free dimension 3. Torsion factors and free rank compared with independent determinantal oracle; noncycles rejected; residue ranges, boundary lifts, cycle representatives checked.
- 12 prime-field Betti comparisons with direct image enumeration over p=2,3,5, and three independent mod-8 class counts for multiplication 2,4,8. No floating-point rank calculation in final oracle.
- 13 malformed packet/operation/input controls rejected: nondividing, zero-before-nonzero, negative or boolean diagonal; four corrupted inverse/basis witnesses; substituted matrix; invalid chain square; invalid elementary operations. Legitimate sign-changed free basis accepted and changed coordinates as expected.
No false acceptance found in tested valid-domain matrices/quotients. Finite-instance testing, not general Smith or integral homology theorem proof.

### FV-28 — formal Smith predicate scope (Tab 1)

Existing Lean check verifies only (U*A)*V=S and four inverse identities. For A=S=diag(2,3) with all four basis matrices identity, checker equations hold but 2 does not divide 3. True Smith factors are (1,6), by gcd of entries and determinant. Similarly A=S=[[1,1],[0,1]] with identity bases satisfies checker but S is not diagonal. These are direct mathematical scope counterexamples, not false acceptance by the Python verify_basis (which requires diagonal form, nonnegative factors, zero suffix, divisibility and inverse equations). Existing Lean transport and kernel equivalence remain valid. Require explicit full predicate and formal bridge to actual integer invariant factors. Candidate formal/assurance/SmithDiagonalQuotient.lean includes named original-checker countermodels, not yet compiled.

### FV-29 — prime-field validation cannot identify torsion exponent (Tab 1/3)

For complexes C2=C1=Z, C0=0, d2 multiplication by 2,4,8, integral H1 is respectively Z/2, Z/4, Z/8. All three have identical Betti vectors over every prime field (p=2 gives [0,1,1], all odd p [0,0,0]). Actual tests confirmed p=2,3,5 and independent mod-8 quotient cardinalities 2,4,8. Thus even complete prime-field Betti agreement plus rational rank does not characterize integral torsion powers. Python coefficient_check is correctly described as a cross-check; do not promote it to independent complete torsion certificate. Keep unimodular exact-integer witnesses mandatory; use prime-power quotient cardinalities as supplemental diagnostics where appropriate. This is a scope limitation, not a defect in existing prime-field prediction.

### FV-30 — integral quotient fiber and basis binding (Tab 1/3)

Mathematical argument: if S=UAV with integer inverse witnesses, r nonzero diagonal positions, the kernel is carried by the last n-r coordinates of V^-1 x. Incoming D satisfies AD=0, so V^-1 D has zero leading rows. Let M be its tail. Second Smith basis T=U2 M V2 maps incoming image to diagonal lattice. For cycle x, c=U2 tail(V^-1 x); two cycles differ by a boundary iff their c-coordinates agree modulo positive diagonal entries and agree exactly in the zero/free positions. Unit factors contribute trivial summands. Hence H is Z^(n-r-s) plus cyclic factors Z/d_i for d_i>1, provided both Smith predicates and integer transport hypotheses hold. Canonical invariant factors are intrinsic; coordinate representatives are basis-relative. Direct sign-change control: same free quotient with valid U2=1 and U2=-1 sends cycle 3 to 3 and -3 respectively. Bind exported coordinates and boundary lifts to original chain, coefficient ring, degree and exact basis packet. No demonstrated verifier defect.

Candidate formal/assurance/SmithDiagonalQuotient.lean commit a9215886bf056887a05c5fcbe9611d14f22935b5, blob cfa203b0ea9bb46bf450838094d3438f53f0ae8f: diagonal remainder fiber over integer vectors including zero/free coordinate, original checker scope countermodels and named axiom directives. Does NOT establish full rectangular matrix-to-coordinate translation, quotient additive group isomorphism, Smith existence or invariant-factor uniqueness. Candidate assurance/test_assurance_smith_kernel.py commit 7fd5710b542eff7ba5bf60485537eece4000fb2a, blob e714941a762282a457080d1540deec3c3b24ec30: exact original Lean source identity, independent residue fiber reference, substituted wrong reference rejection, named approved-axiom audit for original and candidate declarations. Neither candidate compiled/executed locally; exact transitive axiom lists outstanding. FV-08 remains open, not superseded by finite evidence.

### Reproduction, scope and release

From separate checkout of exact #509 head 71d98a62f25a30fd8ebcf639a59cd12861a47397:
    python -m unittest discover -s "$ASSURANCE_ROOT/assurance" -p test_assurance_smith.py -v
From assurance checkout with trusted pinned Lean/Mathlib and exact #509 checkout:
    MATHOS_SMITH_ROOT="$SMITH_ROOT" MATHOS_MATHLIB_ROOT="$MATHLIB_ROOT" python -m unittest discover -s assurance -p test_assurance_smith_kernel.py -v
Local final log smith_replay.log, source blobs and executed test identity verified. No new release gate closure, no main or production edits, no external human review. Scope decision: focus on #499/#509 integer matrix and quotient core, not full simplicial input, cup products, Steenrod operations, or release/security infrastructure. Next proposed audit: exact local replay receipt provenance and resource isolation (#530 and integrated #533), including previous FV-13/14 and newer source identities.

## Phase VII — trusted local replay, receipts and integrated release boundary

Observed main 43464bc995cfdf33ca88582bd1802c70b86895fe (#533 merge); assurance baseline cbeda5432dbf6651428fc41d285ddbcefc92a16d. #530 is now merged (final head 3685386cb1a11c3be29e04bb37a99429e1dfd705, merge c9f91013918183206a3b444e235d83298937febc). #533 head 03e5d4486d896b2b9f909f0aff56cd994a0289d9, merged to observed main. Exact local_replay.py blob 85241b8b6963608a05a7caff9db3f40a0f4dda56 identical in final #530, #533 and main; theorem_memory.py ead8e759fc03d9082e138eeec1278bb96e3a77b8 unchanged from prior review. Reviewed local_replay.py in full, theorem-memory load/resolve/verify path, HTTP replay-request route/authorization source (app.py blob 5efb1d1611f1df129acde7ab4c42e0e4e80d02ed), LOCAL_REPLAY.md e86e1e3ec23ef250692d556a89e73b0c7ecda86c and integration handoff 2777aff01bb10f9fe706306b1decf9c48c253693. Not a full application penetration test, browser review or deployment acceptance.

### Actual independent execution

Local exact copy of local_replay.py verified using git hash-object (85241b8b6963608a05a7caff9db3f40a0f4dda56). Isolated theorem_memory dependency fixture supplied exact _json/_digest/_id/profile definitions and placeholder classes; no actual memory replay or kernel verdict fabricated or executed. Synthetic SQLite schema/records, no production data. Executed assurance/test_assurance_local_replay.py commit ce48da70bdd708ea1651237f3070c5971557922a, local/remote blob f455e129b993ae50f1085de74f8c160594b0d076: 4/4 methods passed, 1.049s, ResourceWarning treated as error after closing fixture connections. Log replay_boundary.log. Results:
- 5 invalid request controls rejected (changed budget even with recomputed digest; bool/float budget types; wrong digest; oversized request). Actual read-only connection rejects SQL deletion; original request unchanged.
- Real SQLite WAL snapshot: writer commits quarantine after reader establishes snapshot; existing reader does not see new row, fresh read sees it. This tests actual _connect and SQLite semantics, not full TheoremMemory.replay concurrent lifecycle.
- 7 malformed substituted worker-output controls rejected (non-JSON, over-cap output, wrong record/request IDs, false freshness, true independent review, missing root). Four malformed substituted outputs accepted: semantic_review changed to approved, scope changed to external attestation, duplicate root record, unrelated malformed record appended after matching root. Test assertions deliberately reproduce deficiencies, not security property passes. Worker substitution via unittest mock, no live service, actual kernel or malicious executable.
- Actual harmless subprocess sleeping 10s under test-only 1s deadline: supervisor returned budget_exhausted, fresh_kernel_replay false, checked_records empty, child killed with SIGKILL. Only this process observed, not escape-proof descendant containment. No benchmark claim.

### FV-31 — receipt schema and provenance (confirmed supervisor boundary weakness; Tab 3)

Parent checks envelope digest, fixed request/root, accepted status, freshness boolean, independent_review false and existence of one matching root entry. It does not require exact body fields, semantic_review/scope constants, complete checked-record schemas, uniqueness, exact dependency closure, or mandatory profile-specific provenance. A root-only or inconsistent receipt from substituted trusted-worker output can pass. Normal _receipt producer sets safe fields and authoritative _resolve checks transitive dependencies, so no false mathematical proof acceptance by honest worker or HTTP exploit demonstrated. Request/receipt digest is not signature, attestation or authorization; documented trust assumption remains. Require strict schema/limits, exact expected dependency set/order bound to same read snapshot and profile-specific evidence, distinguish integrity from authenticity; no promotion from receipts alone. Verify actual source/toolchain/cache identity with independent trusted replay or separately authenticated provenance. FV-13 remains open.

### FV-32 — snapshot and quarantine semantics (confirmed; Tab 1/3)

_ReadOnlyMemory opens URI mode=ro, query_only=ON, BEGIN; root lookup and dependency replay use same connection. Source _load checks quarantine in snapshot; _resolve checks shared dependencies once, postorder; positive receipts have all checked items from worker; failures suppress partial checked records. This improves consistent-read semantics over earlier FV-14 but cannot guarantee current validity after later revocation. Actual WAL test demonstrates old snapshot retains old view. Require precise point-in-time receipt labeling, snapshot/evidence generation identity and fresh revalidation at consumption or promotion; do not treat older receipt as permanently valid. No full concurrent replay executed. HTTP plan creation checks stored identity, not current proof validity, and is correctly documented as plan not proof.

### FV-33 — operator resource boundary (Tab 3)

Source policy: 120s overall worker wait, backend timeout 20s per supported subprocess, 32 distinct records, 256 visited dependency edges, 256 KiB per body, 2 MiB aggregate bodies, 8 KiB request, 128 KiB report read cap. Actual shortened timeout passed. Parent writes worker stdout to TemporaryFile and checks report length after exit; read cap not disk-write limit. Child process group kill not hostile-process sandbox; no CPU/RSS/disk/network quotas or cross-invocation concurrency cap. These limitations are documented; no deployed exposure or evasion tested. Require enforced OS isolation and bounded concurrent work for hostile or hosted use; use independent runner attestation. Existing timeout tests do not establish full security gate. No approved deployment.

### FV-34 — release acceptance evidence (Tab 3)

Final #530 head: 15/15 observed workflows passed; Competitive TGA run 46397331636 job 141774571367, step 'Check bounded local replay requests and real kernel receipt' success. #533 head: 11/11 observed workflows passed; faculty-review run 46397663787 job 141775695302 adversarial workflow tests and compile success. Connector returned zero workflow runs for exact main 43464bc995cfdf33ca88582bd1802c70b86895fe at observation. GitHub list_pull_request_reviews returned empty for both #530 and #533; integrated handoff says no independent source reviews returned and requires independent review/operator approval before promotion. Cannot infer whether approval occurred outside observed records; merge is not acceptance. No signed/independent human review verified. Consolidation gate requires exact-main completed push/dispatch runs for pinned Mathlib, Competitive TGA, proof dependency, TOPO-406, TECT evidence and specified ancestry; observed PR success does not satisfy it. Security, distributed, hosted and independent-review gates remain unresolved. #533 is a local RC, not external deployment or funding activation.

### Reproduce and limits

From an exact main checkout containing the audited source:
    PYTHONPATH=. python "$ASSURANCE_ROOT/assurance/test_assurance_local_replay.py" -v
The test does not need Lean or a real proof store; receipt substitutions deliberately target the parent validation boundary. Existing real-kernel test tests/test_local_replay.py requires pinned Lean and MATHOS_TEST_LEAN=1, not independently executed here. Full repository clone and local Lean remain unavailable. No production code changed, no main merge, no external human review, no newly closed gate. Scope decision: review local replay wrapper and #533 release evidence; full browser/HTTP runtime, external security assessment, actual kernel/receipt end-to-end verification remain outstanding. Next proposed cycle: topology induced maps, cup/cohomology and Steenrod certificate scope (remaining #498/#500/#502 research stack), then external benchmark/inventory and scientific review.

## Phase VIII — induced homology maps, cohomology rings and finite Steenrod operations

Observed main 43464bc995cfdf33ca88582bd1802c70b86895fe; assurance baseline 9b0df44dcc4d7ca1e1ba3962c0be060fdce36443. Research PR #498 head df38fe4bf3a5d9c176cbe3d6f63101125acdd696, feature merge 6a71d05e2b59dd393e788aa793e85f6a1c86201c; #500 head e2251d44bd6efa3934ed22d08163c004c1bab77d, feature merge 5cb6ca6ae470d95634850ea56823e66f4facecd2; #502 head 5174401316b6af415cf3aecca1caa5976056475c, feature merge 293dd669d1efdbae176ef6d6b4c2870a479994ba. Each 7/7 historical head workflows successful: pinned Mathlib runs 46333865265, 46333902388, 46333912335 respectively. #502 exact-simplicial-replay job 141569744366 has successful Python steps for simplicial/persistence, induced maps, ring products/pullbacks and higher cup products/operations; not a Lean proof of those algorithms. All four exact-main requests for implementation paths below returned 404; no main integration inferred.

### Actual independent full-core replay (FV-35, Tab 1)

Recovered complete four source modules from exact #502 head and verified local Git blob identities:
- exact_simplicial_homology.py 72b2ed32040abbdbd4000187e7cfd4a385c273e8
- exact_induced_homology.py 9a5fe0209a5955d321cac02bf83aef8ce2c50ab2
- exact_cohomology_rings.py 86f6ceeb7c8b3b0f7eb9b70597db563a77e8364a
- exact_cohomology_operations.py 842466636c55c3fe86fc89fbdd6f90b7a4753253

Executed all four actual modules in isolated local namespace package with no dependency mocks. Independent assurance/test_assurance_topology.py commit 1f298d5f59a4dc1050c4874a6877cdc4ac372d7e, local/remote Git blob 5210ea146f5f27d3c6bcf521d6d5dd8af439bdc4. Four methods passed in 4.937s (not benchmark). Oracle enumerates sets of simplices, boundaries, cocycles and quotient cosets, without production reduction, solving or rank routines; uses supplied representatives solely to establish coordinate correspondence and verifies disjoint cosets and exact cocycle/cycle coverage.
- All 167 downward-closed complexes of nonempty faces on four labeled vertices, including empty; 40,692 ordered cocycle-pair product comparisons, 3,992 square comparisons for every cocycle and admissible square index, 2,150 Bockstein comparisons (signed mod-four arithmetic), including independent quotient equality to Sq1. Homology and cohomology bases independently checked for completeness/uniqueness.
- Full 4-simplex: 1,930 basis pair/cup-index comparisons between production parity-split deletion and independently implemented overlapping interval-cut formula (alternating closed intervals). This is independent algorithmic cross-check, not proof of universal formula equivalence.
- All 205 valid simplicial self-maps of complexes on up to three labeled vertices (including empty); 138 locally order-preserving, actual pullback and naturality verification invoked. 1,761 cycle images and independent image cardinality ranks, 882 cocycle pullback images and 4,426 chain/cochain pairing comparisons. No all-map-pair composition or persistent filtration oracle in this pass.
- RP2 fixture: degree-one Sq1 nonzero; tampered Sq1, Bockstein and ring-product coordinates rejected. Wrong-map binding rejected. Order-reversing/nonordered map restriction checked. No false acceptance found on these tested valid-domain cases. RP2 higher operations checked by actual verifier; independent all-cocycle enumeration confined to small complexes, not RP2. No external mathematical theorem or general refinement established.

### FV-36 — mod-two homology isomorphism is not homotopy equivalence (confirmed scope counterexample; Tab 1/3)

Actual induced_map on 9-edge circle to 3-edge circle via vertex i maps to i mod 3 reports isomorphisms in H0 and H1 over F2 (rank 1, kernel/cokernel zero in each). Direct oriented traversal counts give integral degree 3: each target oriented edge traversed three times. Integral H1 multiplication by 3 is not invertible, so this map is not a homotopy equivalence. This is not a verifier defect: discover_maps explicitly disclaims homotopy equivalence. Preserve map-specific coefficient field and basis binding, do not promote finite mod-two equivalence to homotopy or integral equivalence. The same map is correctly rejected by ordered ring pullback because the chosen vertex orders are not preserved; this is a supported-domain limitation, not mathematical nonexistence of pullback. An unrestricted induced cohomology ring map would need a verified cochain/homotopy transport construction or subdivision.

### FV-37 — quotient descent and Bockstein justification (Tab 1)

Source review: verify_simplicial_map checks normalized chain-map equations including degeneracy; induced_map verifies basis images modulo verified boundary span. Ring verifier verifies complete quotient bases, AW Leibniz on cochain basis pairs, products modulo coboundaries and graded algebra identities. Linearity/bilinearity and verified spans justify extension; source-bound basis data must accompany coordinates. Operation verifier checks actual square images on quotient reps, squares kill incoming coboundary generators, and all cross terms on combined cocycle generators are coboundaries. The finite generator criterion is sound provided bilinearity and span hypotheses: for Q(x)=B(x,x), expand Q(sum g_i) into diagonal terms and pairwise cross terms. Vanishing cross terms modulo boundaries gives linearity and vanishing boundary diagonal terms gives descent. Without cross terms Q(x1,x2)=x1*x2 on F2^2 is zero on each coordinate generator but one on their sum. This is a counterexample to a weaker verifier, not to the original.

New candidate formal/assurance/CupQuadraticDescent.lean commit 4be48bd3947e2f4d877a122dc2f138fe5925bcff, blob f198d92b0e2f82cce030f382033bef7a67772392: abstract additive-monoid cross_sum, diagonal_sum and boundary_invariance over lists of generators, with explicit bilinearity/zero/cross hypotheses and named axiom directives. Not compiled; no named axiom output or Python refinement claimed. Codomain already quotient-valued; proof of cup-i bilinearity, concrete masks-to-spans, diagonal cochain cocycle property and formal quotient transport remain separate obligations.

Bockstein equality to Sq1 checked on quotient basis, not explicitly on all cocycles by production. Mathematical justification: integral lift A of mod-two cocycle has delta A=2B, so delta B=0 in torsion-free integral cochains. Changing lift by 2T changes B by delta T; adding lifts differs from binary lift of sum by 2T, giving additivity modulo coboundaries. For a coboundary choose lift delta C, whose next differential is zero, and use lift independence. This gives quotient descent and linearity; integer cochain pullback commuting with differential yields naturality on ordered maps. Independent small-complex tests above exercise all cocycles and match Sq1. General signed-lift connecting-homomorphism correspondence to Mathlib remains unformalized.

### FV-38 — higher-operation strength and integration (Tab 1/3)

Verified scope is finite F2 computations, not a Lean theorem of the Steenrod axioms or formal identification with a bundled cohomology theory. Basis checks of Cartan/Adem are justified by linearity and multiplication bilinearity on a fixed finite complex, but degree-compatible checks can be vacuous for low-dimensional or contractible examples. Full simplex 4 interval checks exercise formula beyond existing tetrahedron; meaningful nonzero Sq2 and mixed Adem tests on independently curated higher-dimensional spaces remain needed (resource cost may be substantial). No integral or odd-prime operations, homotopy classification or spectral sequences inferred. Exact-main integration of #498/#500/#502 not established; reconcile with other research stacks and fresh release CI before promotion. Existing FV-10/11 not closed.

### Reproduction and limitations

From exact #502 checkout:
    python -m unittest discover -s "$ASSURANCE_ROOT/assurance" -p test_assurance_topology.py -v
Candidate separate abstract Lean file, trusted pinned Mathlib:
    (cd "$MATHLIB_ROOT" && lake env lean "$ASSURANCE_ROOT/formal/assurance/CupQuadraticDescent.lean")
Audit named transitive axioms with existing policy; do not treat unexecuted candidates as proof. Local exact-source log topology_replay.log; no Lean executable, clone DNS unavailable. Four complete core files verified, no whole-repo execution, no persistence-map independent oracle, durable lab lifecycle or external security/benchmark audit. Scope decision: finite operations/core maps plus abstract descent bridge rather than full topology suite. No production code modified, main merge, external human review or new acceptance gate closure. Next proposed cycle: competitive benchmark mapping, evidence packages, live-provider and comparative trial validity; independent review and exact-main release evidence remain open.

## Phase IX — competitive benchmark validity and independent scientific acceptance

Observed main dde92b65228bb22f3f68c80b9f7c8b763ab7c9de (merge #542 local staging); assurance baseline 980525224c83bfe869d71a4729dbbafead6a5ed5. Recovered complete five implementation files and independently matched their Git blobs:
- mathos/research/theorem_benchmark.py 5ea2abf7d4639effddc1473b8f148e58f1df15be
- mathos/research/benchmark_coverage.py d6795de53135e8a8a2bf1fc9eb03888e93f8bbb1
- mathos/research/competitive_trials.py a3bf54025e2bca154855df4b8fc9a6222e614c9f
- mathos/memory/universal_ir.py bce644d24412ddac6f048678151b5f9b8a089b83
- mathos/memory/theorem_schema.py 6577048edd4be8717e65581003a38253349b14a7

Reviewed competitive_gaps.py a6b765acd566acd32859dee6c4f159d50592ffc9, release_evidence.py 1ab1af9ac93741f2165214a50de858ff4368f573, external_prover.py dc6fbb45645e6c3ef2434fbf6ed08bc82e815de3, research_review.py 872fe3e6f558f19559a0b0a100697b5b51cfd5d8 and COMPETITIVE_GAPS.md 3f83aa01ba9f67d1333974deb2fdd4dde08f18d0. The first three benchmark modules and the gate/release modules have the same observed blobs as previous main 43464bc995cfdf33ca88582bd1802c70b86895fe.

### Actual independent structural replay

assurance/test_assurance_benchmarks.py commit 62fa54e5b8100bd9c81a18dc6ecf1e2e3258c01d, local and remote blob b38664deff493be24418afc07cf0f5c93117c7f4. Actual Python execution 5/5 methods passed (0.189s, not a performance benchmark). Isolated namespace package using the five exact files, Init-only theorem_memory dependency fixture with verbatim _json/_digest and Init _contract behavior delegated to exact obligation; unused imports supplied by fail-fast placeholders. No simulated successful kernel verdict, no resolved proof import, no provider/network call, no search/trial execution. Full repository clone remains DNS-blocked. Actual scope: real corpus validator, renderer, alpha matcher, inventory audit, unresolved-row package verifier, trial report verifier and summary arithmetic. All inputs explicitly synthetic; not a native benchmark result. Log benchmark_replay.log.

729 combinations of completed/timeout/failed status across three repetitions and two policies, two test cases, checked against separately calculated denominator and counts (1,458 policy summaries). All passed. Completed packages in these cases have only unresolved rows; no resolved proof claimed. 21 negative controls rejected or correctly flagged: 5 inventory (missing/unexpected/duplicate/wrong-revision/invalid manifest), 4 split (exact duplicate, alpha duplicate, negation, shared family), 6 package (missing/duplicate row, forged score, root on unresolved row, excess attempts, wrong digest), 6 trial (missing/duplicate trial, changed summary, wrong policy config, forged independent review, mismatched action budget). These are structural tests, not comparative experiments.

### FV-39 — inventory correspondence versus semantic translation (Tab 1/3)

Matching caller-authored two-symbol manifest/corpus returns exact_inventory_coverage true with semantic_fidelity not_reviewed and independent_curation not_established. The auditor checks IDs and caller-supplied revision/URL/mapping tags, not external dataset retrieval or equivalence of original Lean theorem and mapped proposition. Correct scoped behavior; no false official coverage demonstrated. Require independently frozen upstream dataset revision, all native test declarations and original formal environment, explicit supported/unsupported mapping list, exact declaration source identities, proof of equivalence (or explicitly justified specialization, excluded from native exact-translation score) and independently reviewed prove/refute labels. Count unmapped/unsupported native cases in full-corpus denominator; report supported subset separately. Existing inventory gate scope explicitly limited; do not describe as complete MiniF2F/ProofNet/PutnamBench coverage. No official inventory retrieved or native mapping independently certified in this cycle.

### FV-40 — semantic and source-family leakage (Tab 1)

Exact graph duplicate, renamed binders, single explicit negation and shared family names across train/test correctly rejected. Three semantically related synthetic cross-split pairs accepted when given different family labels, even using same source symbol: training P = forall n : Nat, n = n, test P and True; test not not P (P is provable, so this pair does not require classical double-negation elimination in general); test 0 = 0 (specialization of P). Existing source explicitly promises syntactic alpha/negation checks only, not decision procedure for semantic equivalence. Scope counterexamples, not proof of leakage in actual benchmark corpus. Require independent family grouping, same native source identity across splits rejected or explicitly justified, near-duplicate/definitional-equivalence and specialization screening, and blind post-freeze review. Public library theorem reconstruction cannot establish absence of model pretraining contamination; report separately, use independently held-out novel fixtures where feasible, never claim that matching checks establish independence. No general semantic equivalence decision procedure proposed.

### FV-41 — proof content vs experimental execution (Tab 3)

Actual verify_package on unresolved synthetic rows rejects missing/duplicate coverage, incorrect score, unresolved proof root, excess attempt count, wrong frozen digest. It accepts arbitrary nonempty provider_model, negative elapsed and malformed attempt list entries within count; summarize counts these as search_actions. Actual competitive_trials.verify rejects missing/duplicate trial coverage, altered summary, policy/budget mismatch and forged independent review. But accepts copied unresolved packages across repetitions, mixed declared model names across repetitions, reversed trial order, arbitrary nonempty revision and altered wall limit with recomputed digest. These are controlled synthetic report inputs, not actual performed trials or resolved proof bypass. Docs explicitly distinguish reproducible proof content and arithmetic from observed execution and resource isolation; malformed metadata is an auditability weakness, and model consistency is not enforced across trials. No externally observed live provider evidence established.

Source run_trial uses fresh POSIX subprocess and wall timeout; scope excludes CPU/RAM/GPU isolation and separate replay cost. _solve receives proposition/negation rather than expected labels, trained_adaptive copies a train-only memory snapshot per test, external_prover request includes exact goal and reviewed term/strategy catalog; provider returns structured proposal, bounded expansion, existing memory admission and exact replay. Positive source design, not independent runtime proof. HTTPS configured model name not immutable authenticated model identity; no conclusion that provider actually ran from replay. Equal action counts not equal compute; provider calls, token/compute cost, internal solver steps, training cost, proof replay cost, timeout losses and hardware must be independently measured.

Require preregistered independently supplied protocol digest (corpus, actual source SHA, pinned Lean/Mathlib/toolchain/import artifacts, exact policies and budgets, immutable provider/model version, ordering/seeds, repetitions), distinct run identities and independently observed receipts for each repetition, actual model consistency and resource logs, strict finite nonnegative timing and attempt schema validation. Keep completed-only medians descriptive; primary success denominator includes all planned case-trials. Unresolved is not refuted; label contradiction must be independently investigated. Report per-case paired outcomes and uncertainty across theorem families, not treating repeated same-case trials as independent new problems. These requirements strengthen experimental provenance, not kernel validity. Do not authorize charges or activate providers.

### FV-42 — exact release scope, independent review and publication (Tab 1/3)

Rechecked documented fixed consolidation scope via GitHub connector: PRs #451 (merge f049f527436109f60d9b4d30be5318fa909788ea), #452 (264608e94afd673b08e3395fd87f42bde5d35785), #453 (617cce79db2ef132c2ef8bf306b5cab62187a75b), #458 (92a2ef32765c3922db95f28b8709429eec7baa24) all merged to main; compare shows each ancestor of observed main (ahead, behind zero, merge base equals respective merge SHA). Exact current-main workflow query returned no runs. #542 head fd1b880ebca73cfb16a6be456a735f2e1b3393eb 11/11 observed workflows successful, not current-main push/dispatch evidence. #542 is local staging with readiness/peer boundary and approval; full staging runtime/security not audited this cycle. Fixed five required exact-main workflow successes missing from observed data; consolidation cannot be established. This is a connector evidence check, not actual execution of release_evidence.audit or independent runner attestation.

Competitive gate source recomputes scoped inventory/proof replay, requires fresh resolved matched external-policy proof for proof_replay (does not infer live authorship), and may add narrow consolidation via live GitHub check. Other gates remain open absent separate evidence. No gate newly closed by this audit. Independent peer evaluation cannot be inferred from repository code, automated tests, PR merges, or generated review packets. Existing results establish standard mathematical constructions and scoped implementation behavior; scientific novelty not established. For publication require precisely stated contribution, native theorem mapping, related-work comparison, independently reproducible exact proof artifacts and fair experimental evidence, attributable independent human review, no unsupported claims of theorem novelty, performance superiority or prize resolution. No external literature survey performed this cycle.

### Reproduction and scope

From complete checkout matching the five audited blobs:
    PYTHONPATH=. python "$ASSURANCE_ROOT/assurance/test_assurance_benchmarks.py" -v
No Lean required for these unresolved-only structural tests. Exact source identities and local test Git blob verified. Full native corpus curation, kernel replay of resolved benchmark evidence, actual external provider, trained-policy lifecycle, real resource comparisons, TGA gate runtime and independent human assessment not performed here. No production modification, main merge, external review, new gate closure, spend or deployment. Scope decision: prioritize benchmark structural validity and release-evidence ancestry over new experiments. Next proposed cycle: reconcile cumulative FV-01 through FV-42 with latest integration/managed replay and staging changes, prioritize actual pinned kernel replay of all candidate refinements and unresolved defects, produce explicit closure criteria and cross-tab acceptance matrix.
