# Semialgebraic certificates and coupled invariant regions

This milestone extends the polynomial Lyapunov engine to constrained
positivity, exact infeasibility witnesses and semialgebraic optimization.
It uses the rational preordering-plus-ideal fragment of real algebraic
geometry; it is not a complete Positivstellensatz decision procedure.

## Proof representation

Use the sparse rational polynomial format from NS_POLYNOMIAL_LYAPUNOV.md.
The region is defined by finitely many inequalities g_i >= 0 and
equalities h_j = 0. A nonnegativity proof for f is the coefficient identity

    f = sum_S (z_S^T G_S z_S) product_(i in S) g_i
          + sum_j q_j h_j.

Here S is a squarefree subset of constraint indices, z_S is any list
of distinct monomials, G_S is a rational symmetric PSD matrix, and
q_j is an arbitrary rational polynomial. An empty product is one.
The checker reconstructs each product, computes exact LDL certificates,
and verifies every coefficient, including cancellations. On the set
all preordering terms are nonnegative and all ideal terms vanish.
The target -1 thus proves infeasibility. A failed identity or PSD
test remains inconclusive.

```python
from mathos.research import semialgebraic_certificates as s
x = [{"powers":[1],"coefficient":"1"}]
one_minus_x = [{"powers":[0],"coefficient":"1"},
               {"powers":[1],"coefficient":"-1"}]
f = [{"powers":[1],"coefficient":"1"},
     {"powers":[2],"coefficient":"-1"}]
g = [x,one_minus_x]
b = [{"constraints":[0,1],"monomials":[[0]],"gram":[[1]]}]
c = s.certificate(1,g,[],f,b,[])
assert c["status"] == "nonnegative_on_set"
assert s.replay(1,g,[],f,c)
```

A separate exact point evaluator checks feasibility and the target
sign at supplied rational coordinates. Only a feasible point with
negative target is a counterexample. The optimization bound entry
point checks a proof of objective-L >= 0 and optionally a feasible
point of objective U. It reports the verified lower bound and the
feasible upper bound independently. If U=L the optimum is attained.
It does not claim an optimizer for an arbitrary constraint system.

## Exact proof discovery

For supplied monomial templates, coefficient matching is a rational
linear system in the independent entries of all symmetric Gram blocks
and coefficients of the equality multipliers. Exact elimination
gives either inconsistent coefficient equations (an obstruction only
to that template), or an affine family. Free parameters are explored
by common denominator and integer numerator height. Every rational
assignment occurs at a finite height; every proposed matrix is checked
by the independent identity and PSD replay.

The hierarchy adds a new template at each degree, with every
squarefree product of the finite inequality list and every monomial
of total degree at most that degree in each block and ideal multiplier.
It consumes one next candidate from each active degree on successive
stages. A difficult low-degree PSD feasibility problem cannot
permanently prevent higher degrees from being explored, provided
individual finite evaluations terminate. A successful proof stops
the hierarchy. No fixed degree, height or dimension cap is imposed.
The enumeration is expensive, and rational PSD feasibility is not
decided in general. Strict inequalities, denominators, real algebraic
coefficient extensions and general Stengle certificates are not
implemented; no completeness over real polynomial positivity is claimed.

## Coupled invariant-region budget

Replay the finite invariant Fourier span and reconstruct its exact
coordinate ODE F and initial point x0. Global existence of this
reference ODE is inherited from the energy argument in
NS_INTERACTION_GEOMETRY.md. For every equality require the exact
polynomial identity L_F h_j=0, so equality holds along the trajectory.
For each inequality require a preordering identity for

    L_F g_i + lambda_i g_i >= 0 on the region, lambda_i >= 0.

Require feasibility of x0. These particular identities yield a
simultaneous invariance argument, stronger than simply checking
the signs at a few boundary points. On any finite time interval,
all polynomial coefficients evaluated along the reference trajectory
are bounded. Replace each g_j value in each squarefree product by
its positive part. By telescoping the product difference, the
original product is bounded below by minus a finite constant times
the sum W of the negative parts of all g_j. The PSD block values
are nonnegative and bounded on the finite interval; equality terms
vanish. Thus g_i' + lambda_i g_i >= -K W for a finite K. The
negative part of each differentiable g_i is absolutely continuous;
almost everywhere its derivative is at most K W when g_i <= 0,
and zero when g_i > 0. Consequently W' <= m K W almost everywhere,
where m is the number of inequalities. Since W(0)=0, Gronwall
implies W=0. This proves simultaneous invariance even at intersections
of the boundaries. No numerical time stepping is used.

Next require constrained certificates of V>=0 and

    -L_F V - c D_s >= 0, c>0,

where D_s is the homogeneous Sobolev fluctuation dissipation
quadratic from the earlier Lyapunov engine. Integrate along the
invariant reference to obtain integral D_s <= V(x0)/c. The existing
finite-support weighted Cauchy-Schwarz inequality yields a reference
mass bound J<=C_s V(x0)/c. This budget is suitable as an ingredient
in the prior critical perturbation argument; this module does not
automatically compose a new PDE perturbation certificate.

For example, the single shear coordinate x'=-x with viscosity one
has D_0=2x^2. Take g_0=1-x^2 and g_1=x^2. Their barriers are
g_0'=2g_1 and g_1'+2g_1=0. The quartic V=3x^2-x^4 is not
globally nonnegative, but on this region V=2g_1+g_0 g_1 and
-V'-D_0=4g_0 g_1. These are exact preordering certificates.
At x0=1/2, V(x0)=11/16, and C_0=2, giving J<=11/8.
At an infeasible initial point the same identities do not admit
a trajectory budget.

## Assurance

Run the regression and scoped formal contracts:

```sh
python -m unittest discover -s tests -p 'test_semialgebraic_certificates.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSSemialgebraic.lean
```

Seven regression cases cover product constraints, ideal
infeasibility, tamper rejection, dovetailed degrees, nontrivial
Gram refinement, optimality, coupled invariant-region budgets,
zero dimension and sparse degree 2000. Six scoped Lean contracts
cover product/sum positivity, ideal vanishing, contradiction,
optimality and scalar integrated dissipation. The full algebraic
checker, coupled barrier Gronwall argument and PDE implication
are not kernel refined. New CI must confirm execution.
No fixed application-level search-degree or coefficient-height
ceiling is imposed; exponential subset enumeration, dense matrix
matching and finite resources remain real costs. General constraint
discovery and arbitrary-data regularity remain outstanding.
No Millennium Prize solution is claimed.
