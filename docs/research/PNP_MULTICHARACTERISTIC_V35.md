# MathOS v35 — simultaneous fixed-characteristic obstructions

v34 evidence passed (46163737685): 23 cases, seven GF(2) proofs,
five GF(3) proofs, eleven SAT witnesses. This release constructs
one guarded CNF family that has a lower bound over EVERY fixed field,
but permits an efficient checked split into two different fields.

## Construction

On a connected loop-free graph with parallel edges allowed, let A
be the binary odd-charge Tseitin CNF from v34. Orient each edge and
encode a ternary flow B using three Boolean indicators X_(e,a)
(a=0,1,2) per edge. Encode exactly one indicator per edge by one
positive triple and three negative pairs. Each vertex requires the
oriented sum of incident labels modulo three to equal its charge
(one at vertex zero, zero elsewhere). For each forbidden local tuple,
include the negative clause of the selected indicators. Thus each
such falsification polynomial is the product of those indicators.
Summing the oriented equations cancels every edge and contradicts
the total charge. For zero charge, all-zero edge labels give a model.
Use disjoint variables for A and B.

The guarded formula F consists of (z OR C) for every clause C of A
and (not z OR C) for every clause C of B. With z=0 the restriction
is A, with z=1 it is B, up to unused variables. Hence F is UNSAT iff
both branches are UNSAT. Ordinary polynomial calculus (PC) over
any field is closed under Boolean restrictions without degree
increase: a multiplication by a fixed variable becomes zero or
a scalar operation; satisfied clauses and Boolean axioms vanish.
Restrict all inactive branch variables arbitrarily as well.

## GF(2) lower bound for ternary flow

We use ordinary PC over a field K of characteristic two, including
Boolean axioms, scalar multiplication, addition and multiplication
by one variable. Pass to a field extension containing a primitive
third root of unity w (over GF(2) this is GF(4), w^2+w+1=0).
A K proof is also a proof over the extension. No division by
characteristic two is needed; 3 is invertible.

Substitute X_(e,a) by the indicator function delta_a(t_e) on
t_e in Z/3. Characters indexed by k in (Z/3)^E form a basis of
functions on edge labels: chi_k(t)=w^(sum k_e t_e).
An ordinary Boolean polynomial of total degree at most D maps
to a character polynomial with support size at most D in each
term, since each factor concerns only one edge. This substitution
is a ring homomorphism. Boolean and one-hot axioms vanish.

Let Bcut be a lower bound for every cut with vertex support
V/3 < |U| <= 2V/3 (V vertices). Suppose 2D < Bcut and D is
at least the initial clause width. On character indices of
support <=D, relate k,l if k-l is the oriented incidence gradient
of a vertex potential u in (Z/3)^V. For such a difference,
at most 2D edges have unequal endpoint potentials. If no level
set of u has size greater than 2V/3, a union of level sets has
balanced size: either one level set has size in (V/3,2V/3],
or all three have size <=V/3 and two can be combined. This
contradicts the cut bound. So a unique dominant value exists;
normalize it to zero. Connectivity means potentials with the
same gradient differ by a constant. This gives a unique
representative with support <=V/3 (in fact strictly smaller).
For successive differences, the sum of normalized potentials
has support <=2V/3. If its support exceeded V/3, its boundary
would be balanced while its gradient still has <=2D nonzeros.
Therefore the sum is the normalized representative and relative
phases w^(sum_v charge_v u_v) compose consistently.

As in v33, map each character to its relative phase times a
formal basis vector of its equivalence class. The kernel
contains all local constraint polynomials. In detail, the
indicator of a forbidden tuple a on a vertex scope expands
as 3^(-d) sum_k w^(-k dot a) chi_k, with d the vertex degree.
Partition its indices into orbits of adding the oriented
incidence row b_v. Within an orbit, coefficients weighted
by relative phases sum to a common factor times
1 + w^delta + w^(2delta), where delta=charge_v-b_v dot a
is nonzero modulo 3. This is zero. All terms in an orbit
have support <=d<=D. The kernel excludes the constant 1.

Addition and scalar multiplication preserve the kernel.
Multiplication by a character shift preserves relative
differences/phases whenever all shifted terms stay within D;
the weighted sum from each old class remains zero. For an
ordinary PC multiplication X_(e,a)*p at degree <=D, either p
is zero or its ordinary degree is <=D-1, because multiplication
by a variable raises degree by one in the ordinary polynomial
ring. Thus each of the three shifts in delta_a times the
substituted p is eligible. Each is in the kernel, so their
linear combination is too. This last argument is deliberately
for ORDINARY PC degree, not arbitrary free Boolean quotient
multiplication in the indicator variables. By induction every
line maps into the kernel; 1 cannot be derived.

The same proof works in any characteristic other than three
after adjoining a third root of unity, but only characteristic
two is needed for the guarded separation.

## All fixed fields, including adaptive choice of one field

If the field has characteristic two, restrict a proof of F to B
and apply the ternary obstruction. If it has any other
characteristic (including zero), restrict to A and apply the
v33/v34 signed-cut obstruction in the binary characters. Each
restriction preserves degree. Thus for F with both charges
inconsistent every single-field ordinary PC proof requires
degree at least max(w0,ceil(Bcut/2)), where w0 is F's initial
clause width. The initial-width bound follows from the branch
restriction plus the definition including all initial CNF
polynomials; equivalently here all F axioms have width at most
one above the maximum branch width, so this lower bound is
for the convention counting ALL input axioms even if unused.
No such claim is made about proofs in mixed fields or stronger
proof systems.

For the torus, Bcut=2s gives L>=s and n=8s^2+1. The
degree-to-size exponent parameter stays bounded. For the
asymptotic MGG expander, use v23/v34's published spectral
premise Bcut>=ceil(V/5) and bounded vertex degree <=8.
The combined number of variables n=4|E|+1 is Theta(V).
Local encoding has a bounded (though large) number of clauses
per vertex, maximum width nine. Consequently L=Omega(n).
Applying the imported IPS size-degree theorem from v34 to
ordinary PC over each fixed field yields size 2^Omega(n).
This statement is per fixed field, not a theorem with
field-uniform constants for growing fields. The proof-size
measure is expanded monomial occurrences, not runtime.
We do not instantiate the asymptotic constant.

## Constructive heterogeneous branch certificates

The checker reconstructs the two restrictions. In A, the v34
GF(2) recipe replays ordinary polynomial additions to 1.
In B, GF(3) admits an ordinary PC proof of a linear flow
contradiction. Let L_e=sum_a X_(e,a), T_e=sum_a a X_(e,a).
The one-hot polynomial and pair axioms derive L_e-1, using a
single ordinary variable multiplication for the triple. At
vertex v take the weighted sum P of forbidden tuple axioms
with weight (oriented sum - charge) modulo 3. Expand:
P=sum_e sign_e T_e prod_{f!=e} L_f - charge prod_f L_f.
The telescoping identity prod L-1=sum_j (L_j-1)prod_{k<j} L_k
shows that subtracting multiples of the one-hot equations
derives sum_e sign_e T_e - charge. Multipliers use disjoint
edge scopes; expansion into monomials gives ordinary variable
multiplications, scalars and additions, of degree <= max(3,d).
All local costs are bounded by a graph-degree-dependent constant.
Global sum cancels edges; balanced addition gives O(n log n)
expanded monomial size. The checker verifies the local identities
and final constant, with exact CNF scope coverage. It checks
the GF(4) geometric orbit factor for each forbidden tuple,
not every global character class.

Both branch refutations establish UNSAT using a selector split
and heterogeneous field reasoning; this is a different proof
model, not a single-field PC proof. If either branch has even/zero
charge, a direct original-CNF witness is verified. Choosing a
single field adaptively does not avoid the fixed-field obstruction;
choosing a different field on each certified restriction does.
No algorithm for finding such decompositions in arbitrary CNFs
is provided. No barrier is claimed overcome.

## Evidence and limitations

Three torus sizes (5,6,7) and two MGG sizes (2,3), all four
charge combinations, 20 cases. The finite expander cases are
small and the degree gap parameter is zero there; larger
expander encodings exceed the existing input caps. Asymptotic
expander statements use the documented proof and imported
spectral and size-degree theorems, not extrapolation from
these cases. At torus sides 6 and 7 the degree bound exceeds
initial guarded width five. The finite checker verifies
structural and local identity premises, restriction equality,
proof recipes, charge controls and exact SAT assignments.
The full character-kernel argument and asymptotic transfer
are not Lean-formalized. No novelty claim, no all-algorithm
SAT lower bound, no numerical finite proof-size lower bound.
All universal P versus NP obligations remain unresolved.

    python -m mathos.research.pnp_multicharacteristic_frontier --checkpoint artifacts/v35.json
    python -m mathos.research.pnp_multicharacteristic_frontier --audit artifacts/v35.json
