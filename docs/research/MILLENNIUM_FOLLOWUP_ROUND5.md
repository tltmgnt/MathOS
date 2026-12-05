# Seven-track research follow-up — 29 November 2026

Base: c6c82307cb33e9ed84e79fa3f98ae07b3dd82ade. This is a mathematical research attempt, not a claim of a Millennium solution. Existing canonical proof states are unchanged. The accompanying runner reuses the exact domain-router contracts and checks new restricted controls; its receipts are domain-replayed, not Lean theorem records. Fresh CI is required.

## Riemann — finite positivity obstruction

Let w=(3+4i)/5 and r>1 rational. The synthetic moment expression
A_n=4-2 Re(w^n)-r^n-r^(-n) is positive for any prescribed finite prefix if r is sufficiently close to 1. Indeed w is not a root of unity: otherwise w+w^(-1)=6/5 would be a rational algebraic integer. Hence each prefix value at r=1 is strictly positive. Continuity gives a common interval for the finite prefix. Yet A_n<=6-r^n eventually becomes negative. Exact independent arithmetic checked prefixes 4, 8, 16 and 32 (r=3/2,65/64,65/64,513/512 respectively), with negativity by indices 6,192,192,1536. This is a synthetic Li-style obstruction, NOT a possible actual zeta zero set. It does not prove RH or disprove Li's criterion. Use the existing external source audit as a distinct reconstruction route; no imported proof is claimed here.

## P versus NP — ordering obstruction

The CNF for x_i=y_i (i=1..n) has 2^n models. With all x variables read first, the residual functions are the 2^n distinct singleton assignments to y. Thus any deterministic ordered read-once branching program with this order needs 2^n states at the cut. Interleaving x_i,y_i needs at most two live states plus rejection. This does not lower bound arbitrary SAT algorithms or all variable orders. At n=16 the bad cut has 65,536 live residuals. The runner uses the existing separator_count for n<=8.

## Navier–Stokes — conditional scalar barrier

If a nonnegative differentiable enstrophy proxy Y satisfies Y'<=-aY+bY^3 for a,b>0 and a>bY(0)^2, then Y never exceeds its initial value and Y(t)<=Y(0) exp(-(a-bY(0)^2)t) during its existence interval. For positive initial data, the derivative at the initial barrier is strictly negative, preventing upward first crossing; then integrate the linear inequality. For zero data use a local bounded coefficient and Gronwall. The unresolved part is deriving an applicable estimate for arbitrary admissible PDE data and establishing continuation; this is not a full PDE proof. External forced-breakdown results are separate.

## Yang–Mills — conditional gap passage

For normalized positive transfer spectral measures supported on [0,q], 0<q<1, every moment is at most q^n. Weak limits preserve that support (e.g. via the portmanteau theorem); equivalently bounds on all moments force no positive mass above q, by comparing c(q+epsilon)^n with q^n. In physical time units, q_a<=exp(-a m) with m>0 uniformly would give an energy gap in the appropriate reconstructed excited spectral sector, provided the nontrivial theory, vacuum separation, spectral convergence and reconstruction are independently established. The runner tests only finite moment bounds and a finite gauge fixture. The non-Abelian 4D limit is still missing.

## Hodge — explicit primitive basis in a known family

For X=(P^1)^(2m) use rational cohomology Q[h_i]/(h_i^2), each h_i an algebraic divisor class. For each noncrossing perfect matching of the ordered factors take product over pairs (a,b), a<b, of (h_a-h_b). Multiplication by L=sum h_i kills this product because (h_a+h_b)(h_a-h_b)=0 for each pair. Thus it is primitive in the middle degree. Under lexicographic order h_1>...>h_2m the leading monomial is the product of opening indices; these sets uniquely determine noncrossing matchings by the stack rule. Distinct leading monomials imply independence. Hard Lefschetz gives middle primitive dimension binom(2m,m)-binom(2m,m-1), equal to the Catalan count, hence the products form a rational algebraic basis. Exact independent checks: dimensions 1,2,5,14,42,132 through 12 factors. This is a constructive description in an already-known algebraic family, not a novel claim about arbitrary smooth projective varieties.

## BSD — local alias with actual rank difference

E_d: y^2=x^3-d^2 x. The classical Fermat right-triangle theorem implies 1 is not a congruent number and E_1 has rank zero (using the usual triangle correspondence). E_5 has the rational point (25/4,75/8), nonintegral, hence nontorsion by Nagell–Lutz for the integral short Weierstrass equation. The curves have the same good-prime traces at 7,11,19,29,41: 0,0,0,-10,10 respectively, by exact point enumeration. Thus even these exact local factors do not determine rank. The repository's local-factor API requires good primes >=5, so the runner uses 7,11,19,29,41. Reduction orders at 7,11,19 are 8,12,20; the torsion divisibility bound is 4, and exact rational doubling twice gives 4P != infinity. The repository's nontorsion routine and local factors are exercised by the new runner. No analytic order at s=1 or general BSD comparison follows. The classical theorems are documented dependencies, not proved here.

## Poincaré — explicit reconstruction controls

Starting from the boundary of a 4-simplex, repeatedly stellar-subdivide a tetrahedron by adding a new interior vertex (1-4 move). Each move preserves PL homeomorphism by replacing the tetrahedron with a triangulation of the same ball rel boundary. The resulting 13 triangulations (0..12 moves) have 5+3k tetrahedra and independently checked mod-2 Betti vector (1,0,0,1). The runner replays rational cohomology and the repository sphere recognizer; this recognizer invokes the known Poincaré theorem. No independent proof for every simply connected closed 3-manifold is obtained.

## Reproduction and status

Run from the repository root:
`python -m mathos.research.millennium_followup_round5`

The independent arithmetic controls above were executed separately from the repository; they do not attest that this Python runner or pinned Lean passes. No full clone or kernel execution was available in the authoring environment. CI runs the exact repository-backed suite. No new prize-level proof, independent novelty assessment, or canonical promotion is claimed.
