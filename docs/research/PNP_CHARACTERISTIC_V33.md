# MathOS v33 — characteristic-dependent algebraic degree separation

v32 evidence CI passed (46159501305): 26/26 cases, seven UNSAT
refutations, nineteen closed spaces, no exhaustion or UNSAT degree
obstruction. v33 replaces undirected random search for obstructions
with a constructive family argument in a different characteristic.

## Model and theorem

Use the same Boolean quotient calculus as v30: initial CNF
falsification polynomials, addition, scalar multiplication, and
multiplication by a variable, with every line of square-free degree
at most D. Scalar multiplication is harmless and is included
explicitly over odd characteristic. The field is fixed per proof.
This is not a lower bound for arbitrary algorithms or proof systems.

Take the s by s torus, s >= 5, with n=2s^2 edge variables and
s^2 vertex parity equations, one odd charge and all others zero.
Encode each degree-four equation by its eight forbidden-assignment
clauses. The CNF is UNSAT by XOR cancellation. Over GF(2), the
sum of the eight falsification indicators at each vertex is its
linear parity mismatch polynomial, since exactly one indicator
is one on a forbidden assignment and all are zero otherwise.
Equality on Boolean inputs implies equality in the square-free
Boolean ring (the monomials form a basis of Boolean functions).
Summing the vertex polynomials cancels each edge twice and yields
1. This gives a degree-four refutation by additions alone, with
8s^2 input clauses and at most 8s^2-1 additions. Since all initial
clauses have degree four, four is also the minimum admissible
degree in this convention.

**Over any field of characteristic different from two, there is
no refutation of degree D < s** (with D >= 4). Thus the same
family has minimum degree four in characteristic two and degree
at least s=sqrt(n/2) in odd characteristic.

## Signed-cut obstruction proof

Use characters y_e=1-2x_e, so y_e^2=1. This is an invertible
degree-preserving change of basis: y_e=(1-2x_e), x_e=(1-y_e)/2.
The monomial y_S is indexed by an edge subset S; multiplication
by y_e sends S to S symmetric difference {e}. This is a bijection
on all monomials, so a product of a degree-D polynomial by y_e
stays within degree D iff every nonzero input term stays within D.
An eligible multiplication by x_e is equivalent to an eligible
multiplication by y_e, since y_e p=p-2x_e p.

Write V=s^2 and delta(U) for the edge cut of vertex set U.
The v22 torus cut argument gives |delta(U)|>=2s whenever
V/3 < |U| <= 2V/3. For completeness: if all rows are mixed,
each contributes at least two horizontal edges; if one row is
full and another empty, each column contributes two vertical
edges; otherwise complement U if needed to have an empty row
and no full row. Every occupied row and column is mixed. If R,C
are their counts, RC>=|U|>=V/3 and R+C>=s, so the boundary has
at least 2(R+C)>=2s edges. This proves the balanced-cut premise,
not just the cut of a particular strip.

On monomials of degree <=D, define S ~ T if S symmetric
difference T = delta(U) for a vertex set U. Since the difference
has at most 2D<2s edges, the balanced-cut bound and connectivity
imply a unique representative U of size <= V/3: all cuts with
the same boundary have the two complementary representatives.
They cannot both be small.

Let sigma(U)=(-1)^(sum of charges in U). Define the relative
sign of S and T as sigma(U). Reflexivity and symmetry are
immediate. For transitivity, if S~T and T~R with small supports
U,W, then S symmetric difference R=delta(U symmetric difference W).
The latter support has size <=2V/3 and its boundary <=2D,
so it too must have size <=V/3. Its sign is sigma(U)sigma(W).
Therefore this is a consistent signed equivalence relation.

For each equivalence class choose one representative R and send
y_S to sigma(U_SR) times a formal independent class vector.
Extend this map linearly, and let K be its kernel. The constant
1 maps to a nonzero class vector, so 1 is not in K.

Every clause polynomial belongs to K. Indeed, on the vertex
scope A its character expansion is
2^-4 product of (1+epsilon_e y_e), where epsilon_e=+1 for
a positive literal and -1 for a negative literal. The forbidden
assignment violates the vertex parity, hence product epsilon_e
is -sigma({v}). Pair terms S and S symmetric difference A;
their relative sign is sigma({v}) and their coefficients have
ratio -sigma({v}). They cancel in the class map.

K is closed under addition and scalar multiplication. It is
also closed under every eligible multiplication by y_e. For
each class, the participating terms move to a single class:
symmetric differences are unchanged and so are their relative
signs. Their weighted coefficient sum remains zero. Distinct
classes need not be assumed independent after multiplication;
a sum of zero contributions still vanishes. Thus K is also
closed under eligible x_e multiplication by the change-of-basis
identity. Induction on proof lines shows every degree-D
derivation lies in K, excluding 1. This establishes the
claimed lower bound. For s=5 the obstruction at D=4 is already
strict; for growing s the degree gap grows.

This is a documented mathematical family proof, not a novelty
claim. The certificate checker independently validates torus
incidence, local parity truth tables, the GF(2) coefficient
sum, odd-field coefficient pair cancellations, and signed-cut
queries at singleton scopes. It checks the numerical premise
2D<2s; the universal balanced-cut and kernel-closure arguments
above supply the inference from premises to the bound. It
does not enumerate the exponentially large dual basis and does
not constitute full machine formalization. No new Lean theorem
is claimed. The on-demand relation oracle solves vertex labels
by graph traversal and returns the unique small support and its
sign, or no relation. It assumes the certified torus charge
rows. The certificate's finite checker supports primes 3 and 5;
the mathematical argument works over any field of odd
characteristic.

## Evidence and cost

Five sides (5,6,8,12,16), two odd-characteristic primes and two
charge variants give twenty cases. The zero-charge twin has
a checked all-zero model and is not credited with an UNSAT
degree lower bound. A balanced strip demonstrates a cut of
size 2s; it is not by itself the universal cut proof. Tests
cover sign composition, eligible multiplication invariance,
tampering and report replay. The implementation retains the
v22 family input cap (512 edge variables). This is a succinct
family-specific obstruction, not an odd-field closure engine
or general degree-lower-bound detector.

The GF(2) proof uses a linear number of addition records in the
family size. The odd-field lower bound concerns maximum degree,
not proof length, runtime or SAT complexity in general. No
claim that degree alone implies an exponential size lower bound
is made. Universal P versus NP obligations remain unresolved.

## Run

    python -m mathos.research.pnp_characteristic_frontier --checkpoint artifacts/v33.json
    python -m mathos.research.pnp_characteristic_frontier --audit artifacts/v33.json
