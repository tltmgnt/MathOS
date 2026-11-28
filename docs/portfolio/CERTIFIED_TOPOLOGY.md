# Certified topology and seven-track infrastructure gap analysis

This milestone adds an executable finite-topology foundation and a distinct
TGA infrastructure overlay. It complements the existing certified analysis,
Hodge cohomology, Poincare validation and domain engines. It does not change
canonical Clay proof obligations or certify an open conjecture.

## Exact finite topology

Use minimal open neighborhoods of each point, represented by a reflexive,
transitive specialization preorder. The convention is x <= y when every
open neighborhood of x contains y. Each minimal neighborhood is an upward
closure; a subset is open precisely when it contains the minimal
neighborhood of every point it contains.

```python
from mathos.research.topology_foundations import (
    FiniteTopology, finite_metric, map_certificate, verify_map,
)
s = FiniteTopology.from_rows([[0, 1], [1]])
t = FiniteTopology.from_rows([[0], [0, 1]])
c = map_certificate(s, t, [1, 0])
assert c["homeomorphism"]
assert verify_map(s, t, [1, 0], c)
assert s.periodic_limits([1]) == [0, 1]
```

- Closure and interior are computed from minimal neighborhoods.
- Connected components are the components of the undirected comparability
  graph: clopen sets are exactly unions of these components.
- T0 is antisymmetry of the specialization preorder. Finite T1 and
  Hausdorff spaces are precisely discrete spaces.
- Finite open covers produce explicit covering indices, at most one
  additional index per newly covered point. This is not a minimal-cover
  optimization algorithm.
- Continuity is monotonicity of the preorder; a failure includes a pair
  witnessing the violated order. The verifier instead checks inverse
  images of minimal opens, a basis of the topology. A homeomorphism
  requires a bijective continuous open map.
- Infinite eventually periodic sequences converge to x iff all points
  in the repeating tail lie in its minimal open neighborhood. This
  demonstrates nonunique limits in non-Hausdorff spaces; arbitrary
  infinite sequences, weak and weak-star convergence are not implemented.
- Exact rational distance matrices are checked for symmetry,
  separation and the triangle inequality. Every finite metric space
  induces the discrete topology. Floats and booleans are rejected.

No fixed application-level point-count ceiling is introduced. Neighborhood
validation, inverse-image checking and metric triangle checks can be
expensive; the dense matrix check is cubic in the carrier size.
These Python results are exact finite-model evidence, not end-to-end
Lean refinement.

## Topological Gap Analysis Omega overlay

```sh
python -m mathos.research.topological_gaps
python -m unittest discover -s tests -p 'test_topology_foundations.py' -v
python -m mathos.research.tga_all_problems --workers 7 --output-dir /tmp/tga-topology
```

The existing simultaneous campaign's joint-topology.json gains a
topology_infrastructure field. It is separate from canonical Clay
proof-route reports and their external-status ledger. The overlay
reuses exact antichain analysis, per-track truth-table controls and
packet replay; the joint shared-dependency union is separately checked.
A pending engineering benchmark does not imply that every related
Mathlib definition or theorem is missing. No automatic promotion is
possible and no percentage of a prize problem solved is computed.

| Track | Next integration benchmark | Boundary |
|---|---|---|
| Navier-Stokes | Sobolev spaces, weak compactness, distributional and nonlinear limit passage | Weak solutions are not global smoothness or breakdown |
| Yang-Mills | Gauge bundles, quotient topology, continuum measure and spectral reconstruction | Finite gaps are not a physical mass gap |
| Riemann | Complex convergence and optional spectral analysis | No all-zero correspondence supplied |
| Hodge | Cohomological comparison, Hodge decomposition and geometric cycle-class maps | Harmonic classes need not yet be realized algebraically |
| BSD | Arithmetic geometry, cohomology and analytic comparison | Local data do not establish rank equality |
| Poincare | Manifold and Ricci-flow reconstruction | Externally established theorem; reconstruction separate |
| P vs NP | Computational models and bit-cost bounds | Topological obstructions are explicitly optional |

## Scoped Mathlib contracts

formal/CertifiedTopology.lean contains four general statements:
composition of continuous maps, continuous compact images, filter
convergence composition and open preimages. They reuse Mathlib, with
printed transitive axiom dependencies, on the existing pinned Lean
4.14.0 / Mathlib revision. They do not refine the Python implementation
or establish weak compactness, Sobolev embeddings, homotopy,
cohomological comparisons or any Millennium result.

CI must confirm execution of the new tests and contracts. The next
mathematical implementation should be precise weak/weak-star topology
and measure/Sobolev integration, then compactness and nonlinear limit
passage, with explicit domains and theorem-level evidence. The other
topological structures remain pending integration benchmarks.

## Integration with recent analysis milestones

The existing [functional analysis](FUNCTIONAL_ANALYSIS.md),
[measure and compactness](MEASURE_COMPACTNESS.md), and
[nonlinear PDE](NONLINEAR_PDE.md) modules supply scoped exact witnesses
for diagonal operators, step integration, weighted Hilbert nets,
weak moving-mode limits, and local scalar PDE/elliptic models.
The corresponding overlay nodes remain pending for general typed
integration and kernel refinement, not because those modules are absent.
