# Symbolic infinite-domain polynomial and sequence reasoning

This milestone builds on the dependent theory and categorical abstraction
engines. It reasons about natural-number polynomial identities on the
entire infinite domain Nat^n, without enumerating the domain. It also
generates exact universal partial-sum propositions and submits them to
pinned Lean/Mathlib using a reviewed induction strategy.

## Symbolic polynomial normal forms

```python
from mathos.research import nat_conjectures as nat
from mathos.research.symbolic_polynomials import certify, verify, theorem

u = nat.universe(3,[
    {"op":"var","index":0},
    {"op":"var","index":1},
    {"op":"var","index":2},
    {"op":"add","left":1,"right":2},
    {"op":"mul","left":0,"right":3},
    {"op":"mul","left":0,"right":1},
    {"op":"mul","left":0,"right":2},
    {"op":"add","left":5,"right":6},
])
c = certify(u,4,7)
assert c["status"] == "identity"
assert verify(u,4,7,c)
```

The flat term DAG contains variables, natural constants, addition and
multiplication. Each node's normal form maps a vector of natural
exponents to its nonnegative integer coefficient. Addition combines
coefficients and multiplication convolves exponent vectors. Equality
of these normal forms is a polynomial identity for every assignment,
including arbitrarily large natural numbers. No finite sampling
assumption or cutoff is used. The certificate includes the exact
normal form of every node, bound to the universe and selected roots.
The verifier replays these operations.

Distinct normal forms admit a separating natural assignment. The
producer takes the nonzero signed difference polynomial and specializes
one coordinate at a time, trying successive natural values until
the remaining polynomial is nonzero. Such a value exists because
a nonzero univariate coefficient polynomial has finitely many roots.
After every variable has been specialized, a nonzero constant
remains. The verifier directly evaluates the original terms at the
witness and checks their inequality. This does not require the
Cartesian product of all coordinate possibilities. The witness and
coefficient values use canonical hexadecimal strings.

For formal admission, call theorem(memory,u,left,right,c) with a
TheoremMemory configured for the pinned Mathlib checkout. A positive
certificate generates the exact universally quantified equality and
uses the reviewed ring tactic. A negative certificate generates
the exact negated closed instance and uses decide. The returned
proof record is replayed through the original kernel-backed memory
contract. A negated instance refutes the universal law mathematically,
but is not a kernel proof of the negation of the entire universal law.
Failed proof search is not negative evidence.

## Symbolic sequences and summation

```python
from mathos.research.symbolic_sequences import (
    summation_certificate, verify_summation, prove_summation,
)

# p(i)=2*i+1, q(n)=n*n
u = nat.universe(1,[
    {"op":"var","index":0},
    {"op":"nat","value":2},
    {"op":"nat","value":1},
    {"op":"mul","left":1,"right":0},
    {"op":"add","left":3,"right":2},
    {"op":"mul","left":0,"right":0},
])
c = summation_certificate(u,4,5,1)
assert c["status"] == "telescoping"
assert verify_summation(u,4,5,1,c)
# With a pinned Mathlib memory:
# result = prove_summation(memory,u,4,5,1,c)
```

For polynomials p and q with one index variable and positive natural
scale k, the checker tests q(0)=0 and the universal polynomial
identity q(n+1)=q(n)+k*p(n). These establish by induction

    k * sum_(i=0)^(n-1) p(i) = q(n)     for every n in Nat.

The exact Lean goal uses Finset.sum, Finset.range, and the same
polynomial DAG under a bound index. The reviewed Mathlib strategy
introduces the index, performs Nat induction, unfolds the successor
sum, distributes multiplication, uses the induction hypothesis
and closes the remaining algebra with ring. Both ordinary and
scaled sum formulas are supported, including the sum of odd numbers
and twice the sum of the first n positive integers. The checked
recurrence alone is insufficient if the initial value is wrong.
Failed sufficient conditions are not automatically a refutation of
every possible sequence identity.

These are universal statements about every finite partial sum of
an infinite indexed sequence, not proofs of convergence or values
of analytic infinite series. The caller supplies the candidate
closed form; automatic recurrence or closed-form discovery is not
implemented.

## Formal contracts and verification

formal/SymbolicInfinite.lean includes general recurrence uniqueness
over an arbitrary type, scaled telescoping for arbitrary Nat
sequences, and the additive-map generator law on Nat. They are
separate pinned Mathlib contracts, not a formal refinement of
the Python normal-form or separating-assignment algorithm.

```sh
python -m unittest discover -s tests -p 'test_symbolic_infinite.py' -v
MATHOS_MATHLIB_ROOT=/path/to/pinned/mathlib4 python -m unittest discover -s tests -p 'test_symbolic_infinite.py' -v
```

Tests include distributivity, concrete refutation, malformed
witnesses, a 300-level squaring DAG with degree 2^300, 90-variable
polynomials, a zero-variable constant case, two partial-sum
formulas, an incorrect initial condition and real pinned Mathlib
replay. CI must confirm execution. There is no application-level
variable, polynomial-degree, term-depth or summation-index cap.
Sparse expansion and coefficients may grow exponentially; large
witness values, Python JSON limits, Lean expression rendering,
tactic resources and finite machine memory remain practical
constraints. The symbolic checker shares arithmetic with its
producer, and Mathlib admission is a separate proof process.

Infinite algebraic structures beyond the reviewed Nat fragment,
general induction synthesis, directed limits, metric completion,
convergence certificates, and complete infinite-domain theorem
transfer remain outstanding. No general decidability claim or
Millennium Prize result is made.
