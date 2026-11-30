# Split rank certificates and verified categorical integration

This integration retains main and the verified symbolic categorical branch
through merge commit d5fc4fbcd207b903080bc7545ede548f16299e14.
PRs #486, #489 and #493 introduce reviewed universal constructions,
symbolic adjunctions and higher coherence. Their source paths are retained
unchanged; shared workflow, README and proof dispatch changes are additive.
The corrected #493 head passed seven workflows and fifteen pinned Mathlib
jobs. Fresh integration CI is required before merging.

The new independent GF(2) certificate has A (m by n), B (m by r),
C (r by n), L (r by m), R (n by r). Replay checks A=B C, L B=I_r
and C R=I_r. Thus B is injective and C surjective as linear maps, and
the rank of A is r. In particular L A=C and A R=B. Python pivot search
generates the witnesses; verification only multiplies matrices.

Lean implements the same matrix equations over ZMod 2 and proves
acceptance implies the equations and the recovery identities for
arbitrary finite dimensions. The Python bridge validates binary masks
before rendering fixed-schema numerical Lean examples, then invokes
pinned Lean using ordinary decide (not native_decide) in CI. No
arbitrary Lean source from the packet is accepted. This is a first
semantic refinement of the certificate, not a proof of the full
Python parser, pivot algorithm, rank theorem in Lean, Smith normal
form, homology, cohomology or Steenrod operations.

The topology drafts #495, #496, #498, #499, #500 and #502 are not included;
their corrected prerequisite and dedicated checks must pass first.
No independent benchmark, mathematical novelty, or deployment approval
is claimed.

Run: python -m unittest discover -s tests -p 'test_rank_factorization.py' -v
Set MATHOS_MATHLIB_ROOT to the pinned Mathlib checkout for the kernel bridge.
