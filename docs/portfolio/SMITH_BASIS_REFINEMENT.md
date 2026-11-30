# Integral Smith basis refinement

Reuse the exact integral Smith transcript to generate integer change-of-basis
matrices U and V and their inverses Ui and Vi, by replay on identity matrices
and reversed inverse elementary operations. The independent verifier does
not call Smith reduction: it checks U A V = S, all four inverse products,
and nonnegative diagonal entries with the required divisibility chain.
This gives explicit unimodular witnesses rather than trusting a claimed rank.

For adjacent integer differentials D and A with AD=0, the first Smith
basis transforms D by Vi, and checks the leading rank(A) rows vanish.
A second Smith basis diagonalizes the remaining integral kernel-image
matrix. For a cycle, transport its kernel coordinates through the second
left change of basis, reduce positive invariant-factor coordinates modulo
their factors (including trivial factor 1), keep remaining free coordinates,
and reconstruct a representative and explicit lift of the removed boundary.
The independent replay checks both Smith certificates and rational ranks;
cycle reconstruction checks x=representative+D*lift over the integers.

Lean defines an executable checker of the basis and inverse equations and
proves the general transport equality U(Ax)=S(Vi x) and the corresponding
kernel equivalence. Numeric instances of the Python packet are rendered
as fixed-schema integer matrices and checked with ordinary decide.
The Lean checker does not establish the Smith diagonal/divisibility
condition, integral quotient classification theorem, or correctness of
the Python translator and search. These remain separate obligations.

Regression fixtures cover all 625 small integer 2x2 matrices, rectangular
and empty shapes, a mixed torsion/free quotient, a noncoordinate kernel,
boundary-equivalent cycles and adversarial mutation. New CI is required.
Stacked on corrected #499; no branch merge or novelty claim.

Run: python -m unittest discover -s tests -p 'test_smith_basis_refinement.py' -v
