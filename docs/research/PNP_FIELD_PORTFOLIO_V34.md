# MathOS v34 — algebraic degree-to-size transfer and field-adaptive proofs

v33 passed evidence CI (46161584050): 20 cases, 10 odd-charge
separations, 10 SAT controls, 134400 local coefficient pair checks,
and a degree lower bound of 16 at 512 toroidal edge variables.

## Generalize the signed-cut argument to expanders

Use the Margulis–Gabber–Galil multigraph of v23, with V=s^2
vertices, n<=4V edge variables, loops omitted and parallel edges
retained. The published spectral bound lambda_2(A)<=5sqrt(2)
for the 8-regular graph implies Laplacian gap >0.9; deleting
loops leaves the Laplacian unchanged. Thus a balanced vertex
set U, V/3<|U|<=2V/3, has boundary at least
0.9 |U|(1-|U|/V) >= V/5. Since boundaries are integral, set
B=ceil(V/5). The v23 exact Bareiss/Sylvester test independently
certifies the finite spectral premise on each configured side.
Connectivity follows from positive gap.

The v33 signed-cut proof only needs connectivity and the lower
bound B on balanced cuts, not the grid geometry. In any fixed
odd-characteristic field, for 2D<B, every cut represented by
the difference of two degree-D monomials has a unique small
vertex representative (size <=V/3). Transitivity holds because
the symmetric difference of two small supports has size <=2V/3;
if it were balanced its boundary would be >=B, impossible.
Signs compose by XOR of vertex charge. The signed equivalence
class map on character monomials annihilates each parity-clause
polynomial by the paired-coefficient argument in v33. Its kernel
is closed under eligible multiplication by a character and hence
by x_e, and excludes 1. The argument applies to D at least the
initial clause width w0, which is <=8. Therefore the minimum
degree of the square-free quotient proof is at least
max(w0,ceil(B/2)) = max(w0,ceil(V/10)) for odd total charge.
At small sizes the bound may be merely the initial width.
The same theorem yields the v33 torus lower bound s.
This is a documented family proof, not a new machine-checked theorem.

## Transfer to ordinary polynomial calculus size

Ordinary polynomial calculus (PC) works with expanded polynomials
in x_e and includes Boolean axioms x_e^2-x_e=0. Its addition,
scalar and variable multiplication rules project to the Boolean
quotient; Boolean axioms project to zero, which is in every
closed subspace. Reduction never increases degree. Hence any
ordinary PC refutation of the same CNF falsification polynomials
with smaller degree would contradict the quotient obstruction.
We use the ordinary 0/1-variable basis, no extension variables.

Import the size-degree theorem of Impagliazzo, Pudlak and Sgall,
*Lower bounds for the polynomial calculus and the Groebner basis
algorithm*, Computational Complexity 8 (1999), 127–144,
https://doi.org/10.1007/s000370050024 (see also
https://doi.org/10.4230/LIPIcs.ITCS.2020.72 for modern context).
For Boolean CNF encodings of bounded initial degree w0, a PC
refutation of monomial size S implies a refutation of degree
at most w0+O(sqrt(n log S)). Thus a degree lower bound L implies
S >= exp(Omega((max(0,L-w0))^2/n)) asymptotically when the gap
grows. Size counts expanded monomial occurrences with repetitions
across lines, not just line count. The constant in Omega is
not instantiated; the report stores the exact rational parameter
(gap^2,n), not a numerical lower bound on finite proof size.
The theorem is imported, not re-proved or formally verified here.

For the torus L=s, n=2s^2, so the parameter is bounded above by
1/2: this particular transfer does NOT prove exponential growth.
For the expander, L>=V/10>=n/40, w0<=8, and n=Theta(V)
(by bounded degree and connectivity). Therefore the parameter
is Omega(n), yielding S>=2^Omega(n) over each fixed odd
characteristic for the asymptotic family. This imports the
published spectral theorem beyond the finite supported sides.
It does not imply an algorithm-independent SAT lower bound
or a lower bound for succinct polynomial circuits, extension
variables or arbitrary changes of field.

## Constructive upper proofs and field selection

For graph parity, use characteristic two. Sum all local clause
falsification polynomials: their sum equals the linear parity
mismatch by equality on the Boolean cube. Sum these linear
equations over vertices to get 1. All lines are square-free
ordinary polynomials, so no free Boolean reduction is needed.
Use balanced addition trees within blocks and across vertices.
The bounded block width makes local expanded monomial size
O(V); at each global tree level total monomial count is O(V),
and there are O(log V) levels. Thus ordinary PC monomial size
is O(V log V), with degree <=8 (<=4 for the torus).
This yields a polynomial-versus-exponential separation for
the same expander CNFs over characteristic two versus fixed
odd characteristic. The replay reports exact monomial occurrence
counts for this particular recipe, not optimum proof lengths.

For an independent characteristic-three route, use cyclic
exact-one triples (x_i,x_(i+1),x_(i+2)) modulo m. Each is encoded
by one positive 3-clause and three negative 2-clauses. The
positive polynomial expands to 1-a-b-c+ab+ac+bc-abc.
Derive abc by multiplying the ab axiom by c; subtract the
three pair axioms and add abc, yielding 1-a-b-c in ordinary
PC degree three. Over GF(3), summing over all m triples gives
m mod 3, a nonzero constant when 3 does not divide m; scale
to 1. When 3 divides m, the periodic assignment 100 is a
checked model. No lower bound against GF(2) for these cyclic
systems is claimed. Both field choices are explicit family
routes, not an automatic optimal-field selector or a universal
SAT portfolio. SAT controls are verified directly.

## Evidence

Seven graph sizes with both charges, nine cyclic sizes, 23
cases total. The deterministic compact proof recipe reconstructs
ordinary polynomial operations and verifies the exact local
identities, global constant or satisfying model. It checks the
v23/v33 premises and the size-transfer parameters, not the
published theorem or its implicit constants. The two largest
expander sides have positive gap parameters; this is not
a measured exponential finite-size lower bound. A separate
small brute-force cycle suite, tampering tests, and standalone
report audit are configured. No new Lean formalization,
measured runtime superiority, novelty claim or P versus NP
conclusion.

    python -m mathos.research.pnp_field_frontier --checkpoint artifacts/v34.json
    python -m mathos.research.pnp_field_frontier --audit artifacts/v34.json
