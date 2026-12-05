"""Synthesize and replay weighted mass invariants for finite natural dynamics.

For x' = A x + b with nonnegative integer coefficients, a nonzero
nonnegative integer weight w is sufficient if w^T A <= w^T and w^T b=0.
This is a restricted exact invariant search, not general invariant inference.
"""
from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure
from mathos.research.research_acceleration import exact_replay


def _nat(x):
    if type(x) is not int or x < 0:
        raise ValueError("nonnegative integer required")
    return x


def _system(matrix, drift):
    if type(matrix) is not list or not matrix or type(drift) is not list:
        raise ValueError("nonempty square matrix and drift vector required")
    n = len(matrix)
    if len(drift) != n or any(type(row) is not list or len(row) != n for row in matrix):
        raise ValueError("dimension mismatch")
    return [[_nat(x) for x in row] for row in matrix], [_nat(x) for x in drift]


def certificate(matrix, drift, weights):
    A, b = _system(matrix, drift)
    if type(weights) is not list or len(weights) != len(A):
        raise ValueError("weight dimension mismatch")
    w = [_nat(x) for x in weights]
    if not any(w):
        raise ValueError("zero weight is not an invariant candidate")
    columns = [sum(w[i]*A[i][j] for i in range(len(A))) for j in range(len(A))]
    offset = sum(x*y for x,y in zip(w,b))
    if offset or any(x>y for x,y in zip(columns,w)):
        raise ValueError("weighted mass condition fails")
    return {"version": "natural-mass-invariant/v1", "matrix": A, "drift": b,
            "weights": w, "columns": columns, "offset": offset}


def verify(matrix, drift, weights, witness):
    try:
        return witness == certificate(matrix, drift, weights)
    except (TypeError, ValueError):
        return False


def candidates(matrix, drift, *, max_weight, budget):
    """Enumerate a caller-bounded positive weight search, including failures.

    Budget counts examined vectors, not successes. Exhaustion is not proof
    that no invariant exists. Zero entries are allowed, but never all zero.
    """
    A,b = _system(matrix, drift)
    if _nat(max_weight) < 1:
        raise ValueError("positive maximum weight required")
    _nat(budget)
    examined = 0
    # Iterative mixed-radix counter avoids materializing the Cartesian product
    # or range pools when the caller selects a large weight bound.
    w = [0]*len(A)
    while examined < budget:
        j = len(w)-1
        while j >= 0 and w[j] == max_weight:
            w[j] = 0
            j -= 1
        if j < 0:
            return
        w[j] += 1
        examined += 1
        try:
            c = certificate(A,b,w)
        except ValueError:
            continue
        yield c


def step_goal(matrix, drift, weights, witness):
    """Translate the actual full matrix update into a universal Nat goal.

    No pre-simplified inequality or sampled state is substituted for A*x+b.
    The trusted backend must establish the result for every natural state.
    """
    if not verify(matrix, drift, weights, witness):
        raise ValueError("invalid mass invariant certificate")
    n = len(matrix)
    nodes = []
    def add(node):
        nodes.append(node)
        return len(nodes)-1
    nat = add({"op":"const","name":"Nat"})
    plus = add({"op":"const","name":"Nat.add"})
    times = add({"op":"const","name":"Nat.mul"})
    le = add({"op":"const","name":"LE.le"})
    def num(k):
        return add({"op":"nat","value":k})
    def app(fn,a,b):
        return add({"op":"app","fn":fn,"args":[a,b]})
    def total(terms):
        out = num(0)
        for t in terms:
            out = app(plus,out,t)
        return out
    xs = [add({"op":"var","binder":j}) for j in range(n)]
    ys = [total([num(drift[i]),*[app(times,num(matrix[i][j]),xs[j])
                               for j in range(n)]]) for i in range(n)]
    before = total(app(times,num(w),x) for w,x in zip(weights,xs))
    after = total(app(times,num(w),y) for w,y in zip(weights,ys))
    root = app(le,after,before)
    for j in reversed(range(n)):
        root = add({"op":"forall","binder":j,"domain":nat,"body":root})
    return {"nodes":nodes,"root":root}


def prove(memory, matrix, drift, weights, witness):
    graph = step_goal(matrix,drift,weights,witness)
    root = memory.admit(graph, {"kind":"strategy","strategy":"nat_linear"},
                        profile=MATHLIB_PROFILE)
    exact_replay(memory,root,graph,MATHLIB_PROFILE)
    return {"goal":graph,"proof":root,"scope":"universal weighted one-step nonincrease"}


def replay(memory, matrix, drift, weights, witness, packet):
    graph = step_goal(matrix,drift,weights,witness)
    if (set(packet) != {"goal","proof","scope"} or packet["goal"] != graph
            or packet["scope"] != "universal weighted one-step nonincrease"):
        raise ValueError("invariant proof packet mismatch")
    return exact_replay(memory,packet["proof"],graph,MATHLIB_PROFILE)


def discover(memory,matrix,drift,*,max_weight,budget):
    """Return separately classified exact candidates and kernel outcomes."""
    for c in candidates(matrix,drift,max_weight=max_weight,budget=budget):
        try:
            packet = prove(memory,matrix,drift,c["weights"],c)
        except ReplayFailure as exc:
            yield {"status":"unresolved","certificate":c,"backend":exc.report}
        else:
            yield {"status":"kernel_checked","certificate":c,"packet":packet}
