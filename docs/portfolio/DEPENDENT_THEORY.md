# Dependent mathematical theory construction

This milestone integrates the open-ended grammar from #387 and adds
kernel-checked inline definitions, typed inhabitant synthesis and
dependency-preserving equality transformations.

## Typed definitions and dependent inhabitants

```python
from remetheon.memory.theorem_memory import TheoremMemory
from mathos.research.dependent_theory import DefinitionLibrary

m = TheoremMemory("theory.sqlite", timeout=30)
library = DefinitionLibrary(m)
# Pi type: for every n : Nat, produce an element of Fin (n+1).
typ = {"nodes":[
    {"op":"const","name":"Nat"},
    {"op":"var","binder":0},
    {"op":"const","name":"Nat.succ"},
    {"op":"app","fn":2,"args":[1]},
    {"op":"const","name":"Fin"},
    {"op":"app","fn":4,"args":[3]},
    {"op":"forall","binder":0,"domain":0,"body":5}
],"root":6}
for event in library.synthesize("zeroIndex",typ):
    print(event)
    if event["status"]=="defined":
        did = event["id"]
        term = library.apply(did,[{"nodes":[{"op":"nat","value":4}],"root":0}])
        fin5 = {"nodes":[{"op":"const","name":"Fin"},{"op":"nat","value":5},
                          {"op":"app","fn":0,"args":[1]}],"root":2}
        library.define("indexAt4",fin5,term)
m.close()
```

The reviewed core catalog adds congrArg, Eq.trans, Sigma, Subtype,
their constructors, Prod.mk, Fin.mk and Nat.zero_lt_succ. The existing
UMIR dependent binders represent dependent function types. A definition
records an exact closed type T and closed term t. Its independent
type-checking witness is the reflexive equality (t : T) = (t : T)
proved by Eq.refl. Lean's elaborator and kernel, not Python's
syntactic validation, enforce the type. A wrong or unavailable type
check cannot admit a definition. The finite inhabitant templates try
bound variables, primitive constants and finite-index constructors,
wrapping the result in the supplied telescope. The Fin template is
zero with the proof zero < n+1, giving an example where the output
type depends on the input.

Definitions are immutable, content addressed and replayed before use.
They are inline aliases, not generated Lean global constants or a
new trusted environment. A definition application is a proposed
expression; its resulting type must be checked separately.
Expanded expressions are self-contained, and earlier independently
checked inline terms remain valid if the original alias's witness is
later quarantined. Definition names are metadata and never inserted
into Lean source. The user supplies the target type. The finite
inhabitant templates do not discover arbitrary dependent types or
prove a type empty on failure.

## Contextual equality and composition

The new congruence recipe takes a closed explicit equality theorem
a = b and a closed nondependent function f. It constructs the
proof congrArg f h of f a = f b, with the exact source theorem
type-ascribed in the proof. The kernel checks the proposed goal
and rejects an incompatible context. Nested contexts can be
represented by a single closed lambda.

The transitivity recipe composes two closed explicit equality
theorems using Eq.trans. equality_chain accepts any finite iterable
of equality record IDs, progressively composing exact endpoints.
The kernel checks the intermediate terms for definitional equality;
it is not sufficient to have syntactically similar expressions.
The final proof has a transitive dependency on the intermediate
records. No fixed chain-length cap is introduced. Tactic-only proofs
are not currently exportable terms, and dependent transports,
heterogeneous equality, binders requiring capture-sensitive rewriting
and a general rewrite-search algorithm remain outside this API.

Both new recipe kinds are integrated into TheoremMemory admission,
fresh dependency replay, quarantine and portable proof exchange.
The receiving memory checks all records dependency-first. Quarantine
is local to a store; it does not automatically propagate to a
separately imported database. No mathematical claim is accepted
from a status string or an unchecked definition.

## Verification and remaining work

```sh
python -m unittest discover -s tests -p 'test_dependent_theory.py' -v
MATHOS_TEST_LEAN=1 python -m unittest discover -s tests -p 'test_dependent_theory.py' -v
```

The tests exercise dependent inhabitant proposals, ill-typed
definitions, missing-backend deferral, durable replay, checked
function-context lifting, invalid equality joins, portable proof
exchange and dependency quarantine. Real Lean execution must be
confirmed by CI. The earlier #386 repair and #387 grammar checks
passed their returned workflows; #387 merged into the feature branch
rather than main. This PR includes that grammar diff against main.

This is a foundation for verified reusable mathematical structures,
not autonomous construction of new inductive types, new axioms,
general algebraic hierarchies, arbitrary dependent-type synthesis
or original advanced theorems. Expression rendering, replay costs,
finite memory and the pinned backend remain practical constraints.
No Millennium Prize solution is claimed.
