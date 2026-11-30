"""One joint TGA campaign with seven concurrent, bounded research workers."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
from itertools import product
import json
from pathlib import Path
import subprocess

from mathos.proof_analysis.gap_analysis import Claim
from mathos.proof_analysis.tga_engine import minimal_blockers, sorted_sets
from mathos.proof_analysis.tga_level6 import report, replay
from mathos.research.clay_proof_topology import audit_clay_proof_topology, ROUTES_PATH
from mathos.research.hypothesis_pipeline import OBLIGATIONS, ROOT
from mathos.research import millennium_followup_20261124 as round1
from mathos.research import millennium_followup_round2 as round2
from mathos.research import millennium_followup_round3 as round3
from mathos.research import millennium_followup_round4 as round4
from mathos.research.tga_u003 import joint_gap
from mathos.research import topological_gaps, topology_foundations
from mathos.research import product_topology, simplicial_transport
from mathos.research import cyclic_bundles, characteristic_classes, polynomial_forms
from mathos.research import arithmetic_cohomology, simplicial_cup
from mathos.research import nonabelian_forms, periodic_sobolev, torus_de_rham
from mathos.research import riemannian_jets, global_flat_bundles, flat_hodge, geometric_flow
from mathos.research import gh_correspondence, flat_metric_compactness, singularity_models
from mathos.research import concentration_profiles, critical_sobolev, nonlinear_limit_bounds
from mathos.research import ns_local_energy, ns_h1_regularity, pde_energy_stability
from mathos.research import critical_fourier, ns_critical_space, ns_frequency_regularity
from mathos.research import unbounded_spectral, operator_states, quantum_transfer
from mathos.research import euclidean_gaussian, z2_gauge_measure, euclidean_scaling
from mathos.research import compact_haar_characters, planar_nonabelian_gauge, gauge_strong_coupling
from mathos.research import compact_heat_kernel, planar_heat_gauge, running_coupling
from mathos.research import projective_probability, distributional_gaussian, os_limit_forms
from mathos.research import zeta_rectangles, zeta_winding, zeta_prime_side, zeta_li_spectral
from mathos.research import theta_gamma, completed_xi, xi_li_determinant
from mathos.research import xi_zero_isolation, prime_zero_explicit, weil_li_forms
from mathos.research import split_two_descent, elliptic_torsion_extensions, congruent_lfunction
from mathos.research import canonical_heights, rank_one_saturation, refined_bsd
from mathos.research import elliptic_galois, modular_hecke, padic_iwasawa
from mathos.research import scheme_localization, projective_cech, chow_lefschetz
from mathos.research import derived_complexes, filtered_spectral, chow_correspondences
from mathos.research import mixed_tate_filtrations, projective_k0, elliptic_periods, cm_elliptic_cycles
from mathos.research import legendre_periods, legendre_monodromy, legendre_hodge_loci
from mathos.research import kaehler_symbols, dolbeault_hodge, fubini_study
from mathos.research import complex_monge_ampere, separable_calabi_yau, monge_ampere_stability
from mathos.research import torus_ricci_estimates, discrete_log_flow, rosenau_flow
from mathos.research import homogeneous_gauge_flow, bpst_instanton, instanton_energy
from mathos.research import abelian_coulomb, flat_su2_moduli, instanton_gauge_limits
from mathos.research import cubical_z2_gauge, lattice_gauge_transfer, electric_gauge_limit
from mathos.research import su2_haar_network, su2_cubical_measure, su2_strip_transfer
from mathos.research import su2_wilson_heat, su2_wilson_box, perturbative_rg_bounds
from mathos.research import wick_quartic_cutoff, quartic_schwinger_quadrature, quartic_hamiltonian
from mathos.research import torus_gaussian_field, torus_wick_chaos, wick_gibbs_limit
from mathos.research import infinite_lattice_gaussian, lattice_scalar_cluster, scalar_polymer_pressure
from mathos.research import gaussian_spatial_scaling, gaussian_volume_scaling, gaussian_transfer_scaling
from mathos.research import lattice_wick_counterterms, lattice_wick_universality, lattice_wick_gibbs
from mathos.research import plane_wick_local, plane_wick_decoupling, continuum_gap_diagnostics
from mathos.research import continuum_polymer_bounds, continuum_thermodynamic_limits, dependency_polymer_replay
from mathos.research import multiscale_heat_covariance, cosine_tree_clusters, quartic_range_diagnostics
from mathos.research import sparse_quartic_stability, sparse_quartic_limits, wick_connected_diagrams
from mathos.research import quartic_borel, dense_lattice_quartic, quartic_block_flow
from mathos.research import multiscale_block_rg, gaussian_shell_rg
from mathos.research import spatial_fourier_rg, rg_counterterm_trajectory
from mathos.research import extensive_polymer_rg, exact_chain_rg, su2_planar_blocking
from mathos.research import su2_surface_cluster_rg, su2_shared_link_rg
from mathos.research import su2_intertwiner_projector, su2_representation_surface, su2_representation_transfer

# These attacks are concrete research directions, not generated or checked proofs.
TRACKS = {
    "Riemann": ("rh", "Prove a noncircular all-zero spectral identity; for a Hankel approach, isolate the exact uniform-in-shift positivity premise.",
                "Try finite positive prefixes with a later negative form; audit multiplicity, convergence and domain assumptions."),
    "P-versus-NP": ("pnp", "Analyze deterministic SAT decision with an explicit input-bit cost model; keep unrestricted separation as a separate route.",
                    "Stress scan-based propagation with adversarial orderings and distinguish 2-SAT from arbitrary CNF."),
    "Navier-Stokes": ("ns", "Seek a global continuation estimate in each unforced domain, or a fully admissible forced breakdown construction.",
                      "Test scaling and local enstrophy bounds; a conditional finite-time estimate is not global control."),
    "Yang-Mills": ("ym", "Prove a regulator-uniform physical correlation gap for a specified gauge action and justify continuum reconstruction.",
                   "Look for vanishing spectral gaps or small low-energy spectral weights despite finite-cutoff estimates."),
    "Hodge": ("hodge", "Compute primitive rational Hodge classes and algebraic cycle images in a specified nontrivial family, then justify the transfer.",
              "Check invariant dimensions, primitive kernels and whether proposed generators are genuinely algebraic."),
    "Birch-Swinnerton-Dyer": ("bsd", "Establish analytic order versus algebraic rank for a specified family; audit Selmer comparison and finiteness separately.",
                            "Compare local traces and twists; local factors alone cannot establish global rank or the refined formula."),
    "Poincare": ("poincare", "Reconstruct the accepted proof, including surgery, comparison maps and extinction; no new prize solution is sought.",
                 "Check the hypotheses needed for width inequalities across surgery; toy recurrence does not verify the Ricci-flow proof."),
}


def graph_from_register(audit):
    spec = json.loads(ROUTES_PATH.read_text(encoding="utf-8"))
    register = json.loads(OBLIGATIONS.read_text(encoding="utf-8"))
    g = {c["claim_id"]: Claim(c["statement"], "open")
         for t in register["tracks"] for c in t["work_packages"]}
    g.update({b["claim_id"]: Claim(b["statement"], "open")
              for b in spec["candidate_bridges"]})
    targets = {}
    for track in audit["targets"]:
        key = track["model_key"]
        names = []
        for route in track["candidate_routes"]:
            node = "ROUTE:" + route["route_id"]
            g[node] = Claim(route["scope"], "derived", (tuple(route["obligations"]),),
                            "Authored route; mathematical sufficiency not established.")
            names.append(node)
        target = "TARGET:" + key
        g[target] = Claim(key + " project research route", "derived", tuple((n,) for n in names))
        targets[key] = target
    g["POINCARE.published"] = Claim("Accepted external theorem", "established_external")
    g["JOINT_REGISTERED_PROJECT"] = Claim(
        "All registered project routes, including refined BSD and Poincare reconstruction",
        "derived", (tuple(targets.values()),))
    # Not the official minimum: the available registered BSD route is stronger.
    g["JOINT_REGISTERED_WITH_EXTERNAL_POINCARE"] = Claim(
        "Registered six active routes (including refined BSD) and published Poincare",
        "derived", (tuple(targets[k] for k in TRACKS if k != "Poincare") + ("POINCARE.published",),))
    return g, targets


def check_factorization(joint, tracks):
    """Separate combinatorial check for an AND of leaf-disjoint track formulas."""
    supports = [set().union(*map(set, p["minimal_completion_sets"])) for p in tracks]
    if any(a & b for i, a in enumerate(supports) for b in supports[i+1:]):
        raise ValueError("track supports overlap; factorized oracle is inapplicable")
    expected = sorted_sets({frozenset().union(*map(frozenset, choice))
                            for choice in product(*(p["minimal_completion_sets"] for p in tracks))})
    if expected != joint["minimal_completion_sets"]:
        raise ValueError("joint completion factorization mismatch")
    expected_blockers = sorted_sets({frozenset(s) for p in tracks for s in p["minimal_blocking_sets"]})
    if expected_blockers != joint["minimal_blocking_sets"]:
        raise ValueError("joint blocker factorization mismatch")
    return {"status": "PASS", "method": "Cartesian product of disjoint completion antichains; union of track blocker antichains",
            "scope": "Project-internal Boolean graph cross-check, not independent scientific review"}


def topology():
    audit = audit_clay_proof_topology()
    g, targets = graph_from_register(audit)
    packets = {}
    for key, target in targets.items():
        p = report(g, target)
        if p.get("finite_oracle", {}).get("status") != "PASS":
            raise ValueError("track oracle did not pass: " + key)
        if p["minimal_completion_sets"] != next(t["minimal_completion_sets"] for t in audit["targets"]
                                                if t["model_key"] == key):
            raise ValueError("registered route mismatch: " + key)
        replay(p)
        packets[key] = p
    joint = report(g, "JOINT_REGISTERED_PROJECT")
    external = report(g, "JOINT_REGISTERED_WITH_EXTERNAL_POINCARE")
    replay(joint)
    replay(external)
    check1 = check_factorization(joint, list(packets.values()))
    check2 = check_factorization(external, [p for k, p in packets.items() if k != "Poincare"])
    return {
        "registered_tracks": packets, "registered_project_joint": joint,
        "registered_external_poincare_joint": external,
        "joint_factorization": {"project": check1, "external_poincare": check2},
        "core_research_model_u003": joint_gap(),
        "topology_infrastructure": topological_gaps.infrastructure_report(),
        "registry_source_sha256": audit["source_sha256"],
        "external_claims_as_of": audit["external_claims_as_of"],
        "scope": "Registered stronger BSD/reconstruction model and separate U003 core model; not interchangeable.",
        "mathematical_certification": "NOT_CERTIFIED",
    }


def run_track(key):
    fn, attack, falsifier = TRACKS[key]
    controls = {}
    failures = []
    # No AI credentials, network, or generated code; every track replays real
    # existing bounded computations. A failing round never hides later rounds.
    for name, module in (("round1", round1), ("round2", round2), ("round3", round3), ("round4", round4)):
        try:
            controls[name] = {"status": "PASS", "result": getattr(module, fn)()}
        except Exception as exc:
            controls[name] = {"status": "FAIL", "error_type": type(exc).__name__, "message": str(exc)}
            failures.append(name)
    return {"track": key, "status": "BOUNDED_CONTROLS_PASS" if not failures else "FAILED",
            "controls": controls, "failed_rounds": failures, "next_attack": attack,
            "adversarial_check": falsifier, "new_proof_generated": False,
            "mathematical_certification": "NOT_CERTIFIED"}


def write(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def campaign(out, workers=7):
    if type(workers) is not int or not 1 <= workers <= 7:
        raise ValueError("workers must be 1..7")
    out = Path(out).resolve()
    if out.is_relative_to(ROOT) and not out.is_relative_to(ROOT / "artifacts"):
        raise ValueError("repository outputs must be under artifacts/")
    out.mkdir(parents=True, exist_ok=False)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    # Snapshot provenance for actual inputs; Git SHA identifies the checkout,
    # not an independent external attestation.
    sources = (Path(__file__), Path(round1.__file__), Path(round2.__file__), Path(round3.__file__), Path(round4.__file__),
               Path(topological_gaps.__file__), Path(topology_foundations.__file__),
               Path(product_topology.__file__), Path(simplicial_transport.__file__),
               Path(cyclic_bundles.__file__), Path(characteristic_classes.__file__),
               Path(polynomial_forms.__file__), Path(arithmetic_cohomology.__file__),
               Path(simplicial_cup.__file__),
               Path(nonabelian_forms.__file__), Path(periodic_sobolev.__file__),
               Path(torus_de_rham.__file__),
               Path(riemannian_jets.__file__), Path(global_flat_bundles.__file__),
               Path(flat_hodge.__file__), Path(geometric_flow.__file__),
               Path(gh_correspondence.__file__), Path(flat_metric_compactness.__file__),
               Path(singularity_models.__file__),
               Path(concentration_profiles.__file__), Path(critical_sobolev.__file__),
               Path(nonlinear_limit_bounds.__file__),
               Path(ns_local_energy.__file__), Path(ns_h1_regularity.__file__),
               Path(pde_energy_stability.__file__),
               Path(critical_fourier.__file__), Path(ns_critical_space.__file__),
               Path(ns_frequency_regularity.__file__),
               Path(unbounded_spectral.__file__), Path(operator_states.__file__),
               Path(quantum_transfer.__file__),
               Path(euclidean_gaussian.__file__), Path(z2_gauge_measure.__file__),
               Path(euclidean_scaling.__file__),
               Path(compact_haar_characters.__file__), Path(planar_nonabelian_gauge.__file__),
               Path(gauge_strong_coupling.__file__),
               Path(compact_heat_kernel.__file__), Path(planar_heat_gauge.__file__),
               Path(running_coupling.__file__),
               Path(projective_probability.__file__), Path(distributional_gaussian.__file__),
               Path(os_limit_forms.__file__),
               Path(zeta_rectangles.__file__), Path(zeta_winding.__file__),
               Path(zeta_prime_side.__file__), Path(zeta_li_spectral.__file__),
               Path(theta_gamma.__file__), Path(completed_xi.__file__), Path(xi_li_determinant.__file__),
               Path(xi_zero_isolation.__file__), Path(prime_zero_explicit.__file__), Path(weil_li_forms.__file__),
               Path(split_two_descent.__file__), Path(elliptic_torsion_extensions.__file__), Path(congruent_lfunction.__file__),
               Path(canonical_heights.__file__), Path(rank_one_saturation.__file__), Path(refined_bsd.__file__),
               Path(elliptic_galois.__file__), Path(modular_hecke.__file__), Path(padic_iwasawa.__file__),
               Path(scheme_localization.__file__), Path(projective_cech.__file__), Path(chow_lefschetz.__file__),
               Path(derived_complexes.__file__), Path(filtered_spectral.__file__), Path(chow_correspondences.__file__),
               Path(mixed_tate_filtrations.__file__), Path(projective_k0.__file__),
               Path(elliptic_periods.__file__), Path(cm_elliptic_cycles.__file__),
               Path(legendre_periods.__file__), Path(legendre_monodromy.__file__), Path(legendre_hodge_loci.__file__),
               Path(kaehler_symbols.__file__), Path(dolbeault_hodge.__file__), Path(fubini_study.__file__),
               Path(complex_monge_ampere.__file__), Path(separable_calabi_yau.__file__), Path(monge_ampere_stability.__file__),
               Path(torus_ricci_estimates.__file__), Path(discrete_log_flow.__file__), Path(rosenau_flow.__file__),
               Path(homogeneous_gauge_flow.__file__), Path(bpst_instanton.__file__), Path(instanton_energy.__file__),
               Path(abelian_coulomb.__file__), Path(flat_su2_moduli.__file__), Path(instanton_gauge_limits.__file__),
               Path(cubical_z2_gauge.__file__), Path(lattice_gauge_transfer.__file__), Path(electric_gauge_limit.__file__),
               Path(su2_haar_network.__file__), Path(su2_cubical_measure.__file__), Path(su2_strip_transfer.__file__),
               Path(su2_wilson_heat.__file__), Path(su2_wilson_box.__file__), Path(perturbative_rg_bounds.__file__),
               Path(wick_quartic_cutoff.__file__), Path(quartic_schwinger_quadrature.__file__), Path(quartic_hamiltonian.__file__),
               Path(torus_gaussian_field.__file__), Path(torus_wick_chaos.__file__), Path(wick_gibbs_limit.__file__),
               Path(infinite_lattice_gaussian.__file__), Path(lattice_scalar_cluster.__file__), Path(scalar_polymer_pressure.__file__),
               Path(gaussian_spatial_scaling.__file__), Path(gaussian_volume_scaling.__file__), Path(gaussian_transfer_scaling.__file__),
               Path(lattice_wick_counterterms.__file__), Path(lattice_wick_universality.__file__), Path(lattice_wick_gibbs.__file__),
               Path(plane_wick_local.__file__), Path(plane_wick_decoupling.__file__), Path(continuum_gap_diagnostics.__file__),
               Path(continuum_polymer_bounds.__file__), Path(continuum_thermodynamic_limits.__file__), Path(dependency_polymer_replay.__file__),
               Path(multiscale_heat_covariance.__file__), Path(cosine_tree_clusters.__file__), Path(quartic_range_diagnostics.__file__),
               Path(sparse_quartic_stability.__file__), Path(sparse_quartic_limits.__file__), Path(wick_connected_diagrams.__file__),
               Path(quartic_borel.__file__), Path(dense_lattice_quartic.__file__), Path(quartic_block_flow.__file__),
               Path(multiscale_block_rg.__file__), Path(gaussian_shell_rg.__file__),
               Path(spatial_fourier_rg.__file__), Path(rg_counterterm_trajectory.__file__),
               Path(extensive_polymer_rg.__file__), Path(exact_chain_rg.__file__), Path(su2_planar_blocking.__file__),
               Path(su2_surface_cluster_rg.__file__), Path(su2_shared_link_rg.__file__),
               Path(su2_intertwiner_projector.__file__), Path(su2_representation_surface.__file__), Path(su2_representation_transfer.__file__),
               ROOT / "mathos/proof_analysis/tga_engine.py",
               ROOT / "mathos/proof_analysis/tga_level6.py")
    source_hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    topo = topology()
    write(out / "joint-topology.json", topo)
    results = {}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        tasks = {pool.submit(run_track, key): key for key in TRACKS}
        for task in as_completed(tasks):
            key = tasks[task]
            try:
                result = task.result()
            except Exception as exc:
                result = {"track": key, "status": "FAILED", "error_type": type(exc).__name__,
                          "mathematical_certification": "NOT_CERTIFIED"}
            results[key] = result
            write(out / (key + ".json"), result)
    if source_hashes != {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}:
        raise RuntimeError("research sources changed during execution")
    if topo["registry_source_sha256"] != audit_clay_proof_topology()["source_sha256"]:
        raise RuntimeError("protected registry changed during execution")
    failed = [key for key in TRACKS if results[key]["status"] != "BOUNDED_CONTROLS_PASS"]
    summary = {"schema": "mathos.tga.all-problems/1", "source_commit": commit, "workers": workers,
               "track_count": len(results), "tracks": {key: results[key]["status"] for key in TRACKS},
               "failed_tracks": failed, "source_sha256": source_hashes,
               "registry_source_sha256": topo["registry_source_sha256"],
               "artifact_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob("*.json"))},
               "new_millennium_proofs": 0, "live_model_calls": 0, "global_promotion": "NONE",
               "mathematical_certification": "NOT_CERTIFIED", "level_6_certified": False}
    write(out / "summary.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=7)
    args = parser.parse_args()
    result = campaign(args.output_dir, args.workers)
    print(json.dumps(result, indent=2))
    return int(bool(result["failed_tracks"]))


if __name__ == "__main__":
    raise SystemExit(main())
