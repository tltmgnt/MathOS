# Constructive real algebraic witness strategies

This milestone extends PARAMETER_REAL_QE.md with an executable
root/sector choice rule. A replayed parameter CAD describes the
winning strategy or counterstrategy for each parameter cell. The
new evaluator realizes those choices at the actual preceding
coordinates, including exact algebraic parameters and opponent
moves. It does not substitute the sample from a generic CAD cell
for a dependent witness.

## Exact input descriptors

A coordinate is either {"rational":"7/3"} or
{"polynomial":[sparse terms],"interval":["1","2"]}.
For coordinate d, the polynomial has d exponents (the preceding
d-1 coordinates, followed by the new coordinate). Specialize the
preceding coordinates in the exact ordered algebraic tower,
take the squarefree part, and require exactly one distinct real
root in the open rational interval with nonroot endpoints.
An identically zero defining polynomial or an ambiguous interval
is rejected. This also allows a root of a polynomial whose
coefficients depend on earlier algebraic inputs.

For example, with first coordinate 2, the second coordinate
descriptor with polynomial y^2-x and interval (1,2) represents
the positive square root of two. No decimal approximation is
used. The interface accepts real algebraic points over the
represented preceding coordinate field, not arbitrary real
oracles or transcendental numbers.

## Locating the actual cell

At each actual prefix, specialize the corresponding verified
projection level and construct the squarefree root union U.
For an input value x, compute the Sturm variation V(x) over the
ordered algebraic field, and compute V(-infinity) from the
leading coefficients and degrees. For squarefree U the variation
at a root (zeros omitted) is its right-hand limiting variation:
the first Sturm term changes from the sign opposite its derivative
to the derivative's sign. Zeros of later chain terms do not
change the variation because their neighbors have opposite signs.
Consequently V(-infinity)-V(x) counts roots at or below x.
If this count is k, the ordered stack cell index is 2k for a
nonroot, or 2k-1 for a root. This avoids comparing two unrelated
algebraic extension objects representing the same numerical value.

Recheck the actual specialized polynomial degrees and exact
sign vector against the selected generic stack cell. The CAD
projection and lifting soundness argument is inherited from
RECURSIVE_REAL_CAD.md and PARAMETER_REAL_QE.md: the order and
sign membership of sections and sectors do not vary inside
their parent cell. This is a documented analytic/algebraic
dependency, not a complete Lean formalization.

## Executing a dependent strategy

At a true existential or false universal stack, choose the
recorded winning cell index. Isolate the actual specialized union
roots with exact Sturm counts, and construct the corresponding
root if the cell is a section. For a sector, select a rational
point between the adjacent nonroot isolating endpoints, or
one unit beyond an outer endpoint. If two isolating intervals
share an endpoint, that endpoint itself is a nonroot rational
point strictly between the roots. For a rootless line choose zero.

The resulting witness is a piecewise root/sector expression:
the selector comes from the generic strategy, the defining
polynomial is the specialized union of the projection level
at the actual prefix, and the root is identified by its ordered
index and isolating interval. The complete certificate and prior
coordinate descriptors suffice to reconstruct it. This provides
an executable dependent choice rule, not a simplified radical
formula or a standalone algebraic-number library.

At a true universal or false existential stack, accept a supplied
opponent coordinate. Locate its actual cell by exact Sturm signs.
Every allowed opponent cell preserves the winner. If no move
is available, return awaiting_opponent rather than inventing
a value. At a terminal path independently evaluate the original
DNF from the actual exact signs and require agreement with the
winning truth value. Extra opponent moves are rejected.

```python
from mathos.research import parameter_real_qe as qe
from mathos.research import constructive_real_strategies as s

# For parameter x, forall y exists z: z=x+y.
fs = [[{"powers":[0,0,1],"coefficient":"1"},
       {"powers":[1,0,0],"coefficient":"-1"},
       {"powers":[0,1,0],"coefficient":"-1"}]]
phi = [[[0,"="]]]
q = ["forall","exists"]
c = qe.eliminate(fs,phi,1,q,3)
x = [{"rational":"7"}]
w = s.play(fs,phi,1,q,3,c,x,[])
assert w["status"] == "awaiting_opponent"
y = [{"rational":"100"}]
z = s.resume(fs,phi,1,q,3,c,x,[],w,y)
assert z["terminal_truth"]
assert s.verify_play(fs,phi,1,q,3,c,x,y,z)
```

The selected section in the last move represents z=107,
not the witness at the generic sample y. The same rule works
with an algebraic parameter or algebraic opponent move.

## Replay and portable partial plays

play first independently verifies the complete parameter-QE
certificate. Each realized move records the prefix cell path,
source, canonical packed coordinate descriptor, exact signs,
and (for a chosen section or sector) a full specialized
root cover. verify_play replays the parameter certificate,
reconstructs the actual prefix from the original input descriptors,
and validates supplied root covers by counts and sign checks.
It rejects mismatched or tampered moves and terminal decisions.

A partial play is a JSON-compatible checkpoint of the realized
prefix. resume verifies that checkpoint against the original
parameters and opponent moves, then replays the prefix and
continues with the additional moves. This is portable game
checkpointing, not a persistent partial CAD construction queue.
The implementation recomputes work on resume rather than
serializing internal algebraic-field objects. The previous
parameter and closed CAD certificate versions are unchanged.

## Verification and limitations

```sh
python -m unittest discover -s tests -p 'test_constructive_real_strategies.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/ConstructiveRealStrategies.lean
```

Six regression cases exercise an irrational parameter, a dependent
algebraic input, actual adversarial moves and partial play replay,
a quantified counterstrategy, strict sector choice at a parameter
of magnitude 10^80, invalid intervals and tamper rejection.
Six scoped Lean contracts cover root witnesses, sector selection
and dependent choice/counterchoice logic. They do not formalize
the full Sturm endpoint convention, ordered field implementation
or CAD correctness. New CI confirmation is required.

No fixed application-level quantifier length, polynomial degree,
parameter magnitude or isolation precision ceiling is introduced.
Nested arithmetic and full CAD construction can be expensive,
and interpreter capacity, memory and time remain genuine limits.
The strategy has a mathematical interpretation on real cells;
this evaluator realizes it on represented exact algebraic inputs.
General symbolic simplification, persistent partial CAD
construction, automatic theorem-memory admission and PDE
integration are not included. No Millennium Prize solution is claimed.
