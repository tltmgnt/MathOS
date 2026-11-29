"""Separate infrastructure-gap overlay for the seven registered research tracks.

This does not alter the canonical Clay routes, claim states or sufficiency
assumptions. Open nodes mean that a complete integration/verification
benchmark has not been established by this overlay, not that Mathlib or
MathOS lacks every component.
"""
import json

from mathos.proof_analysis.gap_analysis import Claim
from mathos.proof_analysis.tga_level6 import report, replay

WORK = {
    "general_topology": "Integrate Mathlib spaces, filters, continuous maps and compact images with typed replay",
    "measure_sobolev": "Bind measure, integration, Lp and Sobolev spaces to exact domain and boundary conditions",
    "weak_compactness": "Replay weak/weak-star compactness and subsequence extraction with applicable hypotheses",
    "nonlinear_limits": "Verify distributional derivatives, lower semicontinuity and nonlinear limit passage",
    "gauge_bundles": "Integrate principal bundles, connections, gauge quotients and curvature",
    "quantum_limits": "Verify tightness, reflection positivity and reconstruction for a specified continuum model",
    "spectral": "Verify operator domains, resolvents, spectral measures and the relevant convergence mode",
    "complex_analysis": "Verify analytic continuation and locally uniform convergence on specified domains",
    "cohomology": "Integrate singular, de Rham and sheaf cohomology with comparison maps",
    "hodge_cycles": "Verify Hodge decomposition and geometric rational cycle-class maps",
    "arithmetic": "Integrate elliptic curves, schemes, etale/Galois cohomology and arithmetic comparison maps",
    "manifold_flow": "Verify manifold structures, Ricci flow, geometric compactness, surgery and extinction",
    "complexity": "Verify computational models, polynomial reductions and actual bit-cost bounds",
    "invariant_bounds": "For any selected topological obstruction, prove a complexity lower-bound transfer in a specified model",
    "formal_refinement": "Connect domain evidence to exact kernel-checked statements with dependency and axiom audits",
}

TRACKS = {
    "Navier-Stokes": ("general_topology", "measure_sobolev", "weak_compactness",
                      "nonlinear_limits", "formal_refinement"),
    "Yang-Mills": ("general_topology", "measure_sobolev", "weak_compactness",
                   "gauge_bundles", "quantum_limits", "spectral", "formal_refinement"),
    "Riemann": ("general_topology", "complex_analysis", "spectral", "formal_refinement"),
    "Hodge": ("general_topology", "cohomology", "measure_sobolev", "hodge_cycles",
              "formal_refinement"),
    "Birch-Swinnerton-Dyer": ("arithmetic", "complex_analysis", "cohomology",
                             "formal_refinement"),
    "Poincare": ("general_topology", "cohomology", "weak_compactness", "manifold_flow",
                 "formal_refinement"),
    "P-versus-NP": ("complexity", "formal_refinement"),
}

BOUNDARIES = {
    "Navier-Stokes": "Weak solutions and finite Galerkin limits do not establish global smoothness or admissible breakdown.",
    "Yang-Mills": "Classical gauge compactness and finite gaps do not construct quantum Yang-Mills or a physical mass gap.",
    "Riemann": "A spectral route is optional and requires an independent operator and exact all-zero correspondence.",
    "Hodge": "Harmonic/cohomological representation alone does not realize rational classes by algebraic cycles.",
    "Birch-Swinnerton-Dyer": "Ordinary topology and local arithmetic data do not determine global rank equality.",
    "Poincare": "Externally established theorem; independent MathOS reconstruction is a distinct benchmark.",
    "P-versus-NP": "Topology is exploratory, not a prerequisite for either complexity-class separation or equality.",
}


def infrastructure_graph():
    graph = {k: Claim(v, "open", note="Integration benchmark pending; existing library coverage not audited.")
             for k, v in WORK.items()}
    for key, deps in TRACKS.items():
        graph["INFRA:" + key] = Claim(
            key + " proposed infrastructure integration", "derived", (deps,),
            "Engineering checklist only; not a sufficient proof route.")
    graph["INFRA:P-versus-NP:optional-topology"] = Claim(
        "Optional topological complexity research", "derived",
        (TRACKS["P-versus-NP"] + ("general_topology", "invariant_bounds"),),
        "Exploratory route, not required by the official conjecture.")
    graph["INFRA:ALL"] = Claim("All seven baseline integration tracks", "derived",
                               (tuple("INFRA:" + key for key in TRACKS),),
                               "Shared tasks are deduplicated; no theorem implication.")
    return graph


def infrastructure_report():
    graph = infrastructure_graph()
    packets = {}
    for key in TRACKS:
        packet = report(graph, "INFRA:" + key)
        if packet.get("finite_oracle", {}).get("status") != "PASS":
            raise ValueError("infrastructure oracle did not pass: " + key)
        replay(packet)
        packets[key] = packet
    joint = report(graph, "INFRA:ALL")
    optional = report(graph, "INFRA:P-versus-NP:optional-topology")
    replay(joint)
    replay(optional)
    # All baseline tracks are conjunctions; independent set-union check.
    expected = sorted(set().union(*(set(deps) for deps in TRACKS.values())))
    if joint["minimal_completion_sets"] != [expected]:
        raise ValueError("shared dependency union mismatch")
    return {
        "schema": "mathos.topology-infrastructure/1",
        "scope": "Proposed integration benchmarks, not canonical Clay proof obligations or repository-wide capability audit",
        "tracks": packets, "joint": joint, "optional_pnp_topology": optional,
        "boundaries": dict(BOUNDARIES),
        "finite_foundations": "mathos.research.topology_foundations",
        "existing_partial_coverage": {
            "measure_sobolev": "docs/portfolio/MEASURE_COMPACTNESS.md",
            "weak_compactness": "docs/portfolio/MEASURE_COMPACTNESS.md",
            "spectral": "docs/portfolio/FUNCTIONAL_ANALYSIS.md",
            "nonlinear_limits": "docs/portfolio/NONLINEAR_PDE.md",
        },
        "scoped_topology_transport": {
            "product_and_weakstar": "mathos.research.product_topology",
            "homotopy_and_cohomology": "mathos.research.simplicial_transport",
            "formal_contracts": "formal/InfiniteTopologyTransport.lean",
            "scope": "Scoped partial implementation; general integration benchmarks remain open",
        },
        "scoped_geometric_arithmetic": {
            "bundle_engine": "mathos.research.cyclic_bundles",
            "characteristic_classes": "mathos.research.characteristic_classes",
            "differential_forms": "mathos.research.polynomial_forms",
            "simplicial_cup": "mathos.research.simplicial_cup",
            "arithmetic_cohomology": "mathos.research.arithmetic_cohomology",
            "formal_contracts": "formal/GeometricArithmeticCohomology.lean",
            "track_relevance": {
                "Navier-Stokes": {"support": "Polynomial exterior calculus and exact differential identities",
                                 "gap": "General Sobolev and nonlinear continuum limit estimates"},
                "Yang-Mills": {"support": "Cyclic covers, transition cocycles and affine abelian curvature",
                               "gap": "Smooth nonabelian gauge bundles, quantum reconstruction and physical mass gap"},
                "Riemann": {"support": "Exact cohomological arithmetic models as optional research tools",
                            "gap": "No zeta zero or spectral correspondence theorem"},
                "Hodge": {"support": "Split Chern classes, rational cups and affine algebraic de Rham exactness",
                          "gap": "Global geometric de Rham/Hodge comparison and arbitrary algebraic cycles"},
                "Birch-Swinnerton-Dyer": {"support": "Finite-field Frobenius-module H1 and Kummer comparison",
                                         "gap": "Arithmetic of global elliptic curves, Selmer and analytic rank"},
                "Poincare": {"support": "Finite cyclic covers, sign lines and cohomology products",
                             "gap": "General manifold bundles and Ricci-flow reconstruction"},
                "P-versus-NP": {"support": "Optional finite invariant computations",
                                "gap": "No reduction or complexity lower-bound transfer"},
            },
            "scope": "Scoped supporting evidence only; no open integration benchmark is closed",
        },
        "scoped_nonabelian_sobolev": {
            "matrix_forms": "mathos.research.nonabelian_forms",
            "periodic_compactness": "mathos.research.periodic_sobolev",
            "global_split_torus_comparison": "mathos.research.torus_de_rham",
            "formal_contracts": "formal/NonabelianSobolev.lean",
            "track_relevance": {
                "Navier-Stokes": {"support": "Periodic Sobolev compactness, time-space approximation and strong L2 product limit",
                                 "gap": "Uniform estimates for the actual PDE family, global regularity or admissible breakdown"},
                "Yang-Mills": {"support": "Polynomial matrix connections, curvature, Bianchi, gauge covariance and trace transgression",
                               "gap": "General smooth compact-group bundles, gauge compactness and quantum continuum mass gap"},
                "Riemann": {"support": "Optional differential and global comparison models",
                            "gap": "No zeta zero classification or exact spectral correspondence"},
                "Hodge": {"support": "Chern-Weil trace forms and split-torus global de Rham ring/period comparison",
                          "gap": "Nontrivial smooth bundles and global projective Hodge/algebraic cycle comparison"},
                "Birch-Swinnerton-Dyer": {"support": "Algebraic split-torus de Rham transport over Q",
                                         "gap": "Global elliptic-curve arithmetic, etale comparison, Selmer and analytic rank"},
                "Poincare": {"support": "Local differential geometry and periodic compactness",
                             "gap": "General manifold geometry, Ricci flow compactness and surgery"},
                "P-versus-NP": {"support": "Optional exact invariant transport",
                                "gap": "No computational lower-bound transfer"},
            },
            "scope": "Scoped supporting evidence only; no canonical proof or general integration node is closed",
        },
        "scoped_global_geometry": {
            "riemannian_jets": "mathos.research.riemannian_jets",
            "flat_bundle_reconstruction": "mathos.research.global_flat_bundles",
            "global_hodge": "mathos.research.flat_hodge",
            "geometric_flow": "mathos.research.geometric_flow",
            "formal_contracts": "formal/GlobalGeometry.lean",
            "track_relevance": {
                "Navier-Stokes": {"support": "Metric differential operators and flat periodic elliptic estimates",
                                 "gap": "Uniform actual PDE family bounds and global regularity or breakdown"},
                "Yang-Mills": {"support": "Global flat bundles and commuting Lie algebra sector heat flow",
                               "gap": "General nonabelian evolution, compactness and quantum reconstruction"},
                "Riemann": {"support": "Explicit geometric spectra as optional operator models",
                            "gap": "No exact correspondence to zeta zeros"},
                "Hodge": {"support": "Flat-torus analytic Hodge decomposition and harmonic representatives",
                          "gap": "General projective Hodge decomposition and algebraic cycle realization"},
                "Birch-Swinnerton-Dyer": {"support": "Scoped global invariant and local-system transport",
                                         "gap": "Arithmetic comparison, global elliptic-curve rank and Selmer theory"},
                "Poincare": {"support": "Riemannian curvature and explicit product Einstein Ricci evolution",
                             "gap": "General Ricci flow, noncollapsing, surgery and proof reconstruction"},
                "P-versus-NP": {"support": "Optional exact finite invariant computations",
                                "gap": "No computational model lower-bound transfer"},
            },
            "scope": "Explicit geometric models only; no canonical proof or general integration node is closed",
        },
        "scoped_geometric_compactness": {
            "finite_gh": "mathos.research.gh_correspondence",
            "flat_metric_family": "mathos.research.flat_metric_compactness",
            "singularity_models": "mathos.research.singularity_models",
            "formal_contracts": "formal/GeometricCompactness.lean",
            "track_relevance": {
                "Navier-Stokes": {"support": "Explicit critical scaling and compactness model distinctions",
                                 "gap": "Actual PDE bounds, concentration exclusion and global regularity or breakdown"},
                "Yang-Mills": {"support": "Four-dimensional curvature-energy concentration benchmark",
                               "gap": "Gauge compactness for solution families, bubbling and quantum continuum mass gap"},
                "Riemann": {"support": "Optional metric-space limits and spectral geometric models",
                            "gap": "No exact all-zero spectral correspondence"},
                "Hodge": {"support": "Metric collapse benchmarks separating geometry from topology",
                          "gap": "Global projective Hodge and algebraic cycle realization"},
                "Birch-Swinnerton-Dyer": {"support": "Optional degeneration and reconstruction models",
                                         "gap": "Global arithmetic comparison, Selmer groups and analytic rank"},
                "Poincare": {"support": "Exact GH witnesses, flat geodesics and product Ricci Type-I rescaling",
                             "gap": "General noncollapsing, Cheeger-Gromov limits, entropy, singularities and surgery"},
                "P-versus-NP": {"support": "Optional finite metric witness verification",
                                "gap": "No complexity lower-bound transfer"},
            },
            "scope": "Explicit metric and singularity benchmarks only; no canonical or general integration node is closed",
        },
        "scoped_critical_limits": {
            "profiles": "mathos.research.concentration_profiles",
            "critical_sobolev": "mathos.research.critical_sobolev",
            "nonlinear_limits": "mathos.research.nonlinear_limit_bounds",
            "formal_contracts": "formal/CriticalLimits.lean",
            "track_relevance": {
                "Navier-Stokes": {"support": "Conditional strong convergence, defect measures and nonlinear power limits",
                                 "gap": "Actual PDE uniform integrability, critical regularity and global existence or breakdown"},
                "Yang-Mills": {"support": "Critical R4 profiles, disjoint bubbles and energy concentration",
                               "gap": "Solution epsilon-regularity, gauge compactness, quantization and quantum mass gap"},
                "Riemann": {"support": "Optional weak-limit and spectral concentration controls",
                            "gap": "No exact spectral-zero correspondence"},
                "Hodge": {"support": "Conditional strong convergence of represented analytic quantities",
                          "gap": "Projective Hodge comparison and algebraic cycle realization"},
                "Birch-Swinnerton-Dyer": {"support": "Optional degeneration benchmarks",
                                         "gap": "Arithmetic comparison, Selmer groups and rank"},
                "Poincare": {"support": "Concentration and loss-of-compactness distinctions",
                             "gap": "Ricci-flow entropy, noncollapsing, singularity structure and surgery reconstruction"},
                "P-versus-NP": {"support": "Optional exact inequality replay",
                                "gap": "No complexity lower-bound transfer"},
            },
            "scope": "Explicit profiles and conditional estimates only; no general integration or canonical node is closed",
        },
        "scoped_pde_energy": {
            "local_energy": "mathos.research.ns_local_energy",
            "h1_regularity": "mathos.research.ns_h1_regularity",
            "relative_energy": "mathos.research.pde_energy_stability",
            "formal_contracts": "formal/PDEEnergy.lean",
            "track_relevance": {
                "Navier-Stokes": {"support": "Independent periodic H1 small-data criterion, exact local energy and relative energy bounds",
                                 "gap": "Arbitrary large data, R3 domain, suitable weak solution partial regularity and global regularity or breakdown"},
                "Yang-Mills": {"support": "Commuting-sector heat flow dissipation law",
                               "gap": "Interacting gauge flow, actual epsilon-regularity and quantum mass gap"},
                "Riemann": {"support": "Optional spectral interpolation and energy inequalities",
                            "gap": "No all-zero spectral correspondence"},
                "Hodge": {"support": "Supporting spectral Sobolev estimates",
                          "gap": "Global projective Hodge and algebraic cycles"},
                "Birch-Swinnerton-Dyer": {"support": "Optional analytic inequality replay",
                                         "gap": "Arithmetic comparison and global rank"},
                "Poincare": {"support": "Supporting geometric flow energy distinctions",
                             "gap": "General Ricci flow entropy, surgery and established proof reconstruction"},
                "P-versus-NP": {"support": "Optional exact certificate verification",
                                "gap": "No complexity lower-bound transfer"},
            },
            "scope": "Explicit periodic models and conditional estimates; no canonical or general integration node is closed",
        },
        "scoped_scale_critical": {
            "fourier_blocks": "mathos.research.critical_fourier",
            "critical_space": "mathos.research.ns_critical_space",
            "frequency_regularity": "mathos.research.ns_frequency_regularity",
            "formal_contracts": "formal/ScaleCritical.lean",
            "track_relevance": {
                "Navier-Stokes": {"support": "Periodic critical Fourier small-data fixed point, dyadic Sobolev bounds, frequency energy and conditional continuation",
                                 "gap": "Actual large-data critical norm control, arbitrary whole-space data and global regularity or breakdown"},
                "Yang-Mills": {"support": "Supporting frequency localization and critical product benchmarks",
                               "gap": "Gauge-invariant critical estimates, interacting flow and quantum mass gap"},
                "Riemann": {"support": "Optional spectral localization and exact multiplier controls",
                            "gap": "No spectral-zero correspondence"},
                "Hodge": {"support": "Supporting fractional spectral Sobolev estimates",
                          "gap": "Projective Hodge comparison and algebraic cycle realization"},
                "Birch-Swinnerton-Dyer": {"support": "Optional analytic inequality infrastructure",
                                         "gap": "Arithmetic comparison, Selmer groups and rank"},
                "Poincare": {"support": "Supporting geometric PDE concentration diagnostics",
                             "gap": "General Ricci-flow analysis, entropy and surgery reconstruction"},
                "P-versus-NP": {"support": "Optional exact finite coefficient certificates",
                                "gap": "No complexity lower-bound transfer"},
            },
            "scope": "Periodic critical Fourier models and conditional estimates; no canonical or general integration node is closed",
        },
        "scoped_spectral_quantum": {
            "unbounded_spectral": "mathos.research.unbounded_spectral",
            "operator_states": "mathos.research.operator_states",
            "quantum_transfer": "mathos.research.quantum_transfer",
            "formal_contracts": "formal/SpectralQuantum.lean",
            "track_relevance": {
                "Navier-Stokes": {"support": "Explicit compact resolvent and heat semigroup trace models",
                                 "gap": "Nonlinear large-data a priori estimates and global regularity or breakdown"},
                "Yang-Mills": {"support": "Positive finite transfer Hamiltonians, reflection Gram, GNS states and spectral gap witnesses",
                               "gap": "Interacting four-dimensional gauge measure, full OS axioms, continuum reconstruction and physical mass gap"},
                "Riemann": {"support": "Unbounded self-adjoint diagonal spectral models with exact counting and projections",
                            "gap": "Independent operator construction and exact multiplicity-preserving correspondence to all nontrivial zeta zeros"},
                "Hodge": {"support": "Spectral projections and compact-resolvent model",
                          "gap": "Global projective Hodge theory and algebraic cycle realization"},
                "Birch-Swinnerton-Dyer": {"support": "Optional spectral and state positivity models",
                                         "gap": "Arithmetic comparison, global elliptic curve L-functions and rank"},
                "Poincare": {"support": "Supporting elliptic spectral and heat-trace models",
                             "gap": "General Ricci flow and reconstruction of the established proof"},
                "P-versus-NP": {"support": "Optional exact rational matrix certificate replay",
                                "gap": "No computational lower-bound transfer"},
            },
            "scope": "Explicit spectral and finite transfer models only; no canonical or general integration node is closed",
        },
        "scoped_euclidean_gauge": {
            "gaussian_measure": "mathos.research.euclidean_gaussian",
            "planar_gauge_measure": "mathos.research.z2_gauge_measure",
            "continuum_scaling": "mathos.research.euclidean_scaling",
            "formal_contracts": "formal/EuclideanGauge.lean",
            "track_relevance": {
                "Yang-Mills": {"support": "Free Gaussian Schwinger moments, reflection Gram, planar Z2 probability and area scaling, explicit OU physical gap",
                               "gap": "Interacting four-dimensional nonabelian gauge measure, uniform continuum gap and full OS reconstruction"},
                "Navier-Stokes": {"support": "Supporting measure and semigroup convergence benchmarks",
                                 "gap": "Actual nonlinear PDE compactness and arbitrary large-data regularity or breakdown"},
                "Riemann": {"support": "Optional exact semigroup spectra and correlation models",
                            "gap": "Independent operator and multiplicity-preserving correspondence to all nontrivial zeta zeros"},
                "Hodge": {"support": "Supporting finite gauge cycle and measure identities",
                          "gap": "Global projective Hodge and algebraic cycle realization"},
                "Birch-Swinnerton-Dyer": {"support": "Optional exact measure and correlation arithmetic",
                                         "gap": "Arithmetic comparison, Selmer groups and global rank"},
                "Poincare": {"support": "Supporting gauge cycle and continuum consistency distinctions",
                             "gap": "General Ricci-flow proof reconstruction"},
                "P-versus-NP": {"support": "Optional exact finite partition and expectation certificates",
                                "gap": "No computational lower-bound transfer"},
            },
            "scope": "Free 0+1-dimensional and planar finite-group models only; no canonical or general integration node is closed",
        },
        "scoped_nonabelian_haar": {
            "characters": "mathos.research.compact_haar_characters",
            "planar_measure": "mathos.research.planar_nonabelian_gauge",
            "strong_coupling": "mathos.research.gauge_strong_coupling",
            "formal_contracts": "formal/NonabelianHaar.lean",
            "track_relevance": {
                "Yang-Mills": {"support": "SU2/SU3 Haar characters, planar gauge measures, strong-coupling KP and Dobrushin bounds, scaling obstruction",
                               "gap": "Weak-coupling four-dimensional scaling, physical transfer spectrum, continuum tightness, full OS reconstruction and mass gap"},
                "Navier-Stokes": {"support": "Optional correlation and convergence majorants",
                                 "gap": "Actual nonlinear PDE estimates and arbitrary large-data regularity"},
                "Riemann": {"support": "Supporting compact-group spectral arithmetic",
                            "gap": "Independent operator and multiplicity-preserving correspondence to all nontrivial zeros"},
                "Hodge": {"support": "Supporting representation and gauge-cycle identities",
                          "gap": "Global projective Hodge and algebraic cycle realization"},
                "Birch-Swinnerton-Dyer": {"support": "Optional character arithmetic benchmarks",
                                         "gap": "Arithmetic comparison, Selmer groups and global rank"},
                "Poincare": {"support": "Supporting gauge and topological cycle models",
                             "gap": "General Ricci-flow proof reconstruction"},
                "P-versus-NP": {"support": "Optional exact tensor multiplicity and cluster majorant replay",
                                "gap": "No computational lower-bound transfer"},
            },
            "scope": "Compact character models and strong-coupling lattice sufficient bounds only; no canonical or general integration node is closed",
        },
        "scoped_weak_coupling": {
            "heat_kernel": "mathos.research.compact_heat_kernel",
            "planar_scaling": "mathos.research.planar_heat_gauge",
            "running_coupling": "mathos.research.running_coupling",
            "formal_contracts": "formal/HeatKernelScaling.lean",
            "track_relevance": {
                "Yang-Mills": {"support": "Compact heat kernel character tails, exact planar refinement, sector comparison and one-loop benchmark",
                               "gap": "Four-dimensional nonperturbative RG, continuum tightness, OS reconstruction and physical mass gap"},
                "Navier-Stokes": {"support": "Supporting heat semigroup and spectral estimates",
                                 "gap": "Actual nonlinear PDE estimates and arbitrary large-data regularity"},
                "Riemann": {"support": "Optional heat trace and compact group spectral arithmetic",
                            "gap": "Independent operator and multiplicity-preserving correspondence to all nontrivial zeros"},
                "Hodge": {"support": "Supporting spectral Casimir and semigroup bounds",
                          "gap": "Global projective Hodge and algebraic cycle realization"},
                "Birch-Swinnerton-Dyer": {"support": "Optional spectral and scale arithmetic",
                                         "gap": "Arithmetic comparison, Selmer groups and global rank"},
                "Poincare": {"support": "Supporting heat kernel and geometric spectral models",
                             "gap": "General Ricci-flow proof reconstruction"},
                "P-versus-NP": {"support": "Optional exact spectral and rational flow certificates",
                                "gap": "No computational lower-bound transfer"},
            },
            "scope": "Compact group heat semigroup, planar scaling and supplied ODE only; no canonical or general integration node is closed",
        },
        "scoped_projective_os": {
            "projective_probability": "mathos.research.projective_probability",
            "distributional_gaussian": "mathos.research.distributional_gaussian",
            "reflection_limits": "mathos.research.os_limit_forms",
            "formal_contracts": "formal/ProjectiveOS.lean",
            "track_relevance": {
                "Yang-Mills": {"support": "Projective cylinder models, distributional Gaussian tightness, reflection quotient and uniform gap limit benchmarks",
                               "gap": "Interacting 4D gauge continuum measure, all Schwinger axioms, consistent time reconstruction and physical gap"},
                "Navier-Stokes": {"support": "Supporting negative Sobolev compact containment and distribution limit estimates",
                                 "gap": "Actual nonlinear compactness and large-data global regularity"},
                "Riemann": {"support": "Optional limit spectral form positivity",
                            "gap": "Independent operator and exact zeta-zero correspondence"},
                "Hodge": {"support": "Supporting distributional and Hilbert-space quotient models",
                          "gap": "Projective Hodge comparison and algebraic cycle realization"},
                "Birch-Swinnerton-Dyer": {"support": "Optional projective consistency arithmetic",
                                         "gap": "Arithmetic comparison and global rank"},
                "Poincare": {"support": "Supporting compact containment and limit-space models",
                             "gap": "General geometric-flow proof reconstruction"},
                "P-versus-NP": {"support": "Optional exact finite marginal and matrix replay",
                                "gap": "No computational lower-bound transfer"},
            },
            "scope": "Explicit Markov and scalar Gaussian models, finite reflection quotients and conditional form limits; no canonical or general integration node is closed",
        },
        "scoped_analytic_zeta": {
            "rectangles": "mathos.research.zeta_rectangles",
            "argument_principle": "mathos.research.zeta_winding",
            "prime_side": "mathos.research.zeta_prime_side",
            "li_spectral": "mathos.research.zeta_li_spectral",
            "formal_contracts": "formal/AnalyticZeta.lean",
            "track_relevance": {
                "Riemann": {"support": "Regularized zeta continuation on Re(s)>-1, whole-rectangle enclosures, argument-principle counts, Euler-product tails, actual first Li coefficient",
                            "gap": "Global zero exclusion or all-index positivity, full functional equation refinement, independent operator and multiplicity-preserving xi correspondence"},
                "Navier-Stokes": {"support": "Optional rigorous complex interval and contour replay",
                                 "gap": "Actual nonlinear PDE estimates and arbitrary large-data regularity"},
                "Yang-Mills": {"support": "Supporting spectral determinant and analytic interval benchmarks",
                               "gap": "Interacting four-dimensional continuum construction and mass gap"},
                "Hodge": {"support": "Optional analytic spectral arithmetic",
                          "gap": "Global projective Hodge comparison and algebraic cycle realization"},
                "Birch-Swinnerton-Dyer": {"support": "Direct supporting L-function analytic techniques and prime-power logarithmic derivative models",
                                         "gap": "Elliptic curve L-function continuation, arithmetic comparison and global rank"},
                "Poincare": {"support": "Optional analytic spectral infrastructure",
                             "gap": "General geometric-flow proof reconstruction"},
                "P-versus-NP": {"support": "Optional exact rational contour and prime certificate replay",
                                "gap": "No computational lower-bound transfer"},
            },
            "scope": "Bounded regions and explicit analytic remainder theorems only; no canonical or general integration node is closed",
        },
        "mathematical_certification": "NOT_CERTIFIED",
        "canonical_claim_promotions": 0,
    }


if __name__ == "__main__":
    print(json.dumps(infrastructure_report(), indent=2, sort_keys=True))
