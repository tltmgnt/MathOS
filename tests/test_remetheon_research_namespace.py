"""Regression contracts for relocated research subpackages."""
import ast
import importlib
import inspect
import re
import subprocess
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def legacy_memory_reference(value):
    old = "math" + "os"
    return old + ".memory" in value or old + "/memory" in value


class ResearchNamespaceTests(unittest.TestCase):
    def test_relocated_subpackages_have_no_old_source_files(self):
        for name in ("verify", "millennium_omega", "proof_analysis", "memory"):
            self.assertTrue((ROOT / "remetheon" / name / "__init__.py").is_file())
            self.assertFalse((ROOT / ("math" + "os") / name).exists())

    def test_canonical_verification_imports(self):
        for name in ("rup", "bounded_dpll"):
            mod = importlib.import_module("remetheon.verify." + name)
            self.assertEqual(mod.__package__, "remetheon.verify")

    def test_proof_analysis_namespace(self):
        for name in ("gap_analysis", "research_cost", "tga_engine", "runner"):
            mod = importlib.import_module("remetheon.proof_analysis." + name)
            self.assertEqual(mod.__package__, "remetheon.proof_analysis")

    def test_canonical_atga_imports(self):
        for name in ("atga_repair", "atga_execute", "atga_release", "interface_gaps"):
            mod = importlib.import_module("remetheon.research." + name)
            self.assertEqual(mod.__package__, "remetheon.research")
        old = ROOT / ("math" + "os") / "research"
        self.assertFalse(list(old.glob("atga_*")))
        self.assertFalse((old / "interface_gaps.py").exists())

    def test_canonical_memory_imports(self):
        for name in ("store", "registry", "theorem_memory", "research_cli"):
            mod = importlib.import_module("remetheon.memory." + name)
            self.assertEqual(mod.__package__, "remetheon.memory")

    def test_no_active_legacy_memory_imports(self):
        old = "math" + "os"
        prefix = old + ".memory"
        paths = subprocess.check_output(
            ["git", "ls-files", "-z", "--", "*.py"], cwd=ROOT
        ).decode().split("\0")
        failures = []
        for path in filter(None, paths):
            if path.split("/")[0] not in (old, "remetheon", "remetheonx", "tests", "scripts", "apps"):
                continue
            source = (ROOT / path).read_text(encoding="utf-8")
            if old not in source or "memory" not in source:
                continue
            for node in ast.walk(ast.parse(source, filename=path)):
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and not node.level:
                    names = [node.module or ""]
                    if node.module == old and any(a.name == "memory" for a in node.names):
                        names.append(prefix)
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    # Dynamic imports, mock patch targets and executable command strings.
                    if legacy_memory_reference(node.value):
                        failures.append(f"{path}:{node.lineno}")
                    continue
                else:
                    continue
                if any(n == prefix or n.startswith(prefix + ".") for n in names):
                    failures.append(f"{path}:{node.lineno}")
        self.assertEqual(failures, [], "Unmigrated active memory imports")

    def test_workflows_use_canonical_memory_paths(self):
        paths = subprocess.check_output(
            ["git", "ls-files", "-z", "--", ".github/workflows"], cwd=ROOT
        ).decode().split("\0")
        failures = []
        for path in filter(None, paths):
            if not path.endswith((".yml", ".yaml")):
                continue
            for line, source in enumerate((ROOT / path).read_text(encoding="utf-8").splitlines(), 1):
                if legacy_memory_reference(source):
                    failures.append(f"{path}:{line}")
        self.assertEqual(failures, [], "Unmigrated workflow memory references")

    def test_reference_detection_and_legacy_storage_contract(self):
        old = "math" + "os"
        for text in (old + ".memory.general_theorem.check",
                     "python -m " + old + ".memory.research_cli",
                     old + "/memory/**"):
            self.assertTrue(legacy_memory_reference(text))
        for text in ("remetheon.memory.store", old + "_memory.db",
                     old + ".research-evidence-chain/v1"):
            self.assertFalse(legacy_memory_reference(text))
        from remetheon.memory.store import MathMemory
        self.assertEqual(inspect.signature(MathMemory).parameters["path"].default,
                         old + "_memory.db")

    def test_standalone_verification_namespace(self):
        names = ("efo", "efo_integration", "evidence_gap", "proof_review",
                 "proof_review_benchmark", "r3b", "r3b_report", "tga_lean_bridge",
                 "tga_theorem", "validation")
        old = "math" + "os"
        for name in names:
            with self.subTest(name=name):
                self.assertFalse((ROOT / old / (name + ".py")).exists())
                self.assertEqual(importlib.import_module("remetheon." + name).__package__,
                                 "remetheon")
        paths = subprocess.check_output(
            ["git", "ls-files", "-z", "--", "*.py", ".github/workflows"], cwd=ROOT
        ).decode().split("\0")
        modules = set(names)
        reference = re.compile(r"\b" + old + r"[./](" +
                               "|".join(re.escape(n) for n in names) +
                               r")\b(?!/)")
        failures = []
        for path in filter(None, paths):
            source = (ROOT / path).read_text(encoding="utf-8")
            if path.startswith(".github/workflows/"):
                for line, value in enumerate(source.splitlines(), 1):
                    if reference.search(value):
                        failures.append(f"{path}:{line}")
                continue
            if path.split("/")[0] not in (old, "remetheon", "remetheonx", "tests", "scripts", "apps"):
                continue
            for node in ast.walk(ast.parse(source, filename=path)):
                if isinstance(node, ast.ImportFrom) and not node.level:
                    name = node.module or ""
                    if name == old and any(a.name in modules for a in node.names):
                        failures.append(f"{path}:{node.lineno}")
                    elif reference.search(name):
                        failures.append(f"{path}:{node.lineno}")
                elif isinstance(node, ast.Import) and any(reference.search(a.name) for a in node.names):
                    failures.append(f"{path}:{node.lineno}")
                elif isinstance(node, ast.Constant) and isinstance(node.value, str) and reference.search(node.value):
                    failures.append(f"{path}:{node.lineno}")
        self.assertEqual(failures, [], "Unmigrated standalone module references")

    def test_relocated_pnp_research_batch(self):
        names = ("pnp_color_domain","pnp_color_domain_external","pnp_color_domain_internal","pnp_color_domain_portfolio","pnp_coloring_external","pnp_coloring_internal","pnp_coloring_portfolio","pnp_coloring_repair","pnp_domain_first_controls","pnp_domain_first_external","pnp_domain_first_internal","pnp_domain_first_portfolio","pnp_focused_sat","pnp_focused_sat_controls","pnp_focused_sat_external","pnp_focused_sat_internal","pnp_focused_sat_portfolio", "pnp_indexed_rup_internal", "pnp_indexed_rup_external", "pnp_indexed_rup_portfolio", "pnp_bucket_cdcl_internal", "pnp_bucket_cdcl_external", "pnp_bucket_cdcl_portfolio", "pnp_indexed_rup", "pnp_bucket_cdcl", "pnp_v18_general_fallback", "pnp_v18_near_hall_portfolio", "pnp_near_hall_model", "pnp_hall_shared_index", "pnp_v18_multifamily", "pnp_bounded_matching", "pnp_hall_witness_memory", "pnp_hall_library_router", "pnp_signed_hall_subsystem", "pnp_hall_rectangular_embedding", "pnp_hall_embedding_search", "pnp_hall_certificate", "pnp_hall_frontier", "pnp_hall_portfolio", "pnp_matching_certificates", "pnp_budgeted_structural_v18", "pnp_unified_discovery_v18", "pnp_unified_discovery_frontier_v18", "pnp_learned_routing_v19", "pnp_learned_routing_frontier_v19", "pnp_conflict_learning", "pnp_conflict_portfolio", "pnp_conflict_frontier", "pnp_xor_subsystem", "pnp_xor_portfolio", "pnp_xor_frontier", "pnp_native_xor_conflict", "pnp_native_xor_portfolio", "pnp_native_xor_frontier", "pnp_incremental_xor_state", "pnp_incremental_xor_frontier", "pnp_affine_projected", "pnp_affine_projected_portfolio", "pnp_affine_projected_frontier")
        old = "math" + "os"
        for name in names:
            with self.subTest(name=name):
                self.assertFalse((ROOT / old / "research" / (name + ".py")).exists())
                self.assertEqual(importlib.import_module("remetheon.research." + name).__package__,
                                 "remetheon.research")
        paths = subprocess.check_output(
            ["git", "ls-files", "-z", "--", "*.py", ".github/workflows"], cwd=ROOT
        ).decode().split("\0")
        reference = re.compile(r"\b" + old + r"\.research\.(" +
                               "|".join(names) + r")\b")
        failures = []
        for path in filter(None, paths):
            source = (ROOT / path).read_text(encoding="utf-8")
            if path.startswith(".github/workflows/"):
                # The old data paths are deliberately retained until frozen-replay review.
                for line, value in enumerate(source.splitlines(), 1):
                    if reference.search(value):
                        failures.append(f"{path}:{line}")
                continue
            if path.split("/")[0] not in (old, "remetheon", "remetheonx", "tests", "scripts", "apps"):
                continue
            for node in ast.walk(ast.parse(source, filename=path)):
                if isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    if not node.level and module == old + ".research":
                        if any(a.name in names for a in node.names):
                            failures.append(f"{path}:{node.lineno}")
                    elif node.level == 1 and path.startswith(old + "/research/"):
                        if module in names or (not module and any(a.name in names for a in node.names)):
                            failures.append(f"{path}:{node.lineno}")
                    elif not node.level and reference.search(module):
                        failures.append(f"{path}:{node.lineno}")
                elif isinstance(node, ast.Import) and any(reference.search(a.name) for a in node.names):
                    failures.append(f"{path}:{node.lineno}")
                elif isinstance(node, ast.Constant) and isinstance(node.value, str) and reference.search(node.value):
                    failures.append(f"{path}:{node.lineno}")
        self.assertEqual(failures, [], "Unmigrated PNP research imports or commands")

    def test_structural_kernel_canonical_identity(self):
        canonical = importlib.import_module("remetheon.research.pnp_structural_kernel")
        legacy = importlib.import_module("math" + "os.research.pnp_structural_kernel")
        self.assertIs(legacy, canonical)
        self.assertIs(legacy.Budget, canonical.Budget)
        self.assertIs(legacy.Exhausted, canonical.Exhausted)
        self.assertEqual(canonical.__package__, "remetheon.research")
        old = "math" + "os"
        failures = []
        for path in (ROOT / "remetheon" / "research").glob("pnp_*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
                if isinstance(node, ast.ImportFrom) and not node.level:
                    name = node.module or ""
                    if name == old + ".research.pnp_structural_kernel" or (name == old + ".research" and any(a.name == "pnp_structural_kernel" for a in node.names)):
                        failures.append(f"{path}:{node.lineno}")
                elif isinstance(node, ast.Import) and any(a.name == old + ".research.pnp_structural_kernel" for a in node.names):
                    failures.append(f"{path}:{node.lineno}")
        self.assertEqual(failures, [], "Canonical consumers must use the canonical structural kernel")

    def test_unified_portfolio_canonical_identity(self):
        canonical = importlib.import_module("remetheon.research.pnp_unified_portfolio")
        legacy = importlib.import_module("math" + "os.research.pnp_unified_portfolio")
        self.assertIs(legacy, canonical)
        self.assertIs(legacy.Slice, canonical.Slice)
        self.assertIs(legacy.DEFAULT_PLANS, canonical.DEFAULT_PLANS)
        self.assertEqual(canonical.__package__, "remetheon.research")

    def test_evidence_benchmark_canonical_identity(self):
        canonical = importlib.import_module("remetheon.research.pnp_evidence_benchmark")
        legacy = importlib.import_module("math" + "os.research.pnp_evidence_benchmark")
        self.assertIs(legacy, canonical)
        self.assertIs(legacy.digest, canonical.digest)
        self.assertIs(legacy.audit, canonical.audit)
        self.assertEqual(canonical.__package__, "remetheon.research")

    def test_evidence_scheduler_canonical_identity(self):
        canonical = importlib.import_module("remetheon.research.pnp_evidence_scheduler")
        legacy = importlib.import_module("math" + "os.research.pnp_evidence_scheduler")
        self.assertIs(legacy, canonical)
        self.assertIs(legacy.train, canonical.train)
        self.assertIs(legacy.audit, canonical.audit)
        self.assertEqual(canonical.__package__, "remetheon.research")

    def test_failure_synthesis_canonical_identity(self):
        canonical = importlib.import_module("remetheon.research.pnp_failure_synthesis")
        legacy = importlib.import_module("math" + "os.research.pnp_failure_synthesis")
        self.assertIs(legacy, canonical)
        self.assertIs(legacy.run, canonical.run)
        self.assertIs(legacy.audit, canonical.audit)
        self.assertEqual(canonical.__package__, "remetheon.research")

    def test_outcome_engine_canonical_identity(self):
        canonical = importlib.import_module("remetheon.research.pnp_outcome_engine")
        legacy = importlib.import_module("math" + "os.research.pnp_outcome_engine")
        self.assertIs(legacy, canonical)
        self.assertIs(legacy.checkpoint, canonical.checkpoint)
        self.assertIs(legacy.MathOSResearchEngine, canonical.MathOSResearchEngine)
        self.assertEqual(canonical.__package__, "remetheon.research")

    def test_outcome_registry_canonical_identity(self):
        canonical = importlib.import_module("remetheon.research.pnp_outcome_registry")
        legacy = importlib.import_module("math" + "os.research.pnp_outcome_registry")
        self.assertIs(legacy, canonical)
        for name in ("Obligation", "OBLIGATIONS", "OBJECTIVES", "decompose"):
            self.assertIs(getattr(legacy, name), getattr(canonical, name))
        self.assertEqual(canonical.__package__, "remetheon.research")

    def test_resolution_refutation_canonical_identity(self):
        canonical = importlib.import_module("remetheon.research.pnp_resolution_refutation")
        legacy = importlib.import_module("math" + "os.research.pnp_resolution_refutation")
        self.assertIs(legacy, canonical)
        for name in ("propose", "verify", "STRATEGIES", "Exhausted", "normalize"):
            self.assertIs(getattr(legacy, name), getattr(canonical, name))
        self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        self.assertIs(canonical.Exhausted, kernel.Exhausted)
        self.assertIs(canonical.normalize, kernel.normalize)

    def test_certificate_routes_canonical_identity(self):
        canonical = importlib.import_module("remetheon.research.pnp_certificate_routes")
        legacy = importlib.import_module("math" + "os.research.pnp_certificate_routes")
        self.assertIs(legacy, canonical)
        for name in ("propose", "verify", "execute", "ROUTES", "normalize", "truth", "brute"):
            self.assertIs(getattr(legacy, name), getattr(canonical, name))
        self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        for name in ("normalize", "truth", "brute"):
            self.assertIs(getattr(canonical, name), getattr(kernel, name))

    def test_triple_parity_canonical_identity(self):
        canonical = importlib.import_module("remetheon.research.pnp_triple_parity")
        legacy = importlib.import_module("math" + "os.research.pnp_triple_parity")
        self.assertIs(legacy, canonical)
        for name in ("propose", "verify", "block", "signed_family", "BITS"):
            self.assertIs(getattr(legacy, name), getattr(canonical, name))
        self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        router = importlib.import_module("remetheon.research.pnp_certificate_routes")
        self.assertIs(canonical.normalize, kernel.normalize)
        self.assertIs(canonical.truth, kernel.truth)
        self.assertIs(canonical.propose_route, router.propose)
        self.assertIs(canonical.verify_route, router.verify)

    def test_constraint_algebra_canonical_identity(self):
        canonical = importlib.import_module("remetheon.research.pnp_constraint_algebra")
        legacy = importlib.import_module("math" + "os.research.pnp_constraint_algebra")
        self.assertIs(legacy, canonical)
        for name in ("propose", "verify", "solve", "verify_solution", "MODES"):
            self.assertIs(getattr(legacy, name), getattr(canonical, name))
        self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        router = importlib.import_module("remetheon.research.pnp_certificate_routes")
        for name in ("normalize", "truth", "Exhausted"):
            self.assertIs(getattr(canonical, name), getattr(kernel, name))
        self.assertIs(canonical.binary_propose, router.propose)
        self.assertIs(canonical.binary_verify, router.verify)

    def test_compositional_canonical_identity(self):
        canonical = importlib.import_module("remetheon.research.pnp_compositional")
        legacy = importlib.import_module("math" + "os.research.pnp_compositional")
        self.assertIs(legacy, canonical)
        for name in ("components", "search", "verify_certificate",
                     "isolated_obstruction", "verify_obstruction"):
            self.assertIs(getattr(legacy, name), getattr(canonical, name))
        self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        algebra = importlib.import_module("remetheon.research.pnp_constraint_algebra")
        self.assertIs(canonical.normalize, kernel.normalize)
        for name in ("MODES", "propose", "verify"):
            self.assertIs(getattr(canonical, name), getattr(algebra, name))

    def test_recursive_separators_canonical_identity(self):
        canonical = importlib.import_module("remetheon.research.pnp_recursive_separators")
        legacy = importlib.import_module("math" + "os.research.pnp_recursive_separators")
        self.assertIs(legacy, canonical)
        for name in ("search", "verify_certificate", "scope_obstruction", "verify_obstruction"):
            self.assertIs(getattr(legacy, name), getattr(canonical, name))
        self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        algebra = importlib.import_module("remetheon.research.pnp_constraint_algebra")
        compositional = importlib.import_module("remetheon.research.pnp_compositional")
        self.assertIs(canonical.normalize, kernel.normalize)
        self.assertIs(canonical.Exhausted, kernel.Exhausted)
        self.assertIs(canonical.components, compositional.components)
        for name in ("MODES", "propose", "verify"):
            self.assertIs(getattr(canonical, name), getattr(algebra, name))

    def test_reduction_portfolio_canonical_identity(self):
        canonical = importlib.import_module("remetheon.research.pnp_reduction_portfolio")
        legacy = importlib.import_module("math" + "os.research.pnp_reduction_portfolio")
        self.assertIs(legacy, canonical)
        for name in ("PROFILES", "reduce_cnf", "verify_reduction"):
            self.assertIs(getattr(legacy, name), getattr(canonical, name))
        self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        self.assertIs(canonical.normalize, kernel.normalize)

    def test_unified_portfolio_canonical_routes(self):
        unified = importlib.import_module("remetheon.research.pnp_unified_portfolio")
        for alias, name in (
            ("semantic", "pnp_certificate_routes"),
            ("parity", "pnp_triple_parity"),
            ("algebra", "pnp_constraint_algebra"),
            ("components", "pnp_compositional"),
            ("recursive", "pnp_recursive_separators"),
            ("reduction", "pnp_reduction_portfolio"),
        ):
            module = importlib.import_module("remetheon.research." + name)
            self.assertIs(getattr(unified, alias), module)
            self.assertEqual(module.__package__, "remetheon.research")

    def test_evidence_frontiers_canonical_identity(self):
        benchmark = importlib.import_module("remetheon.research.pnp_evidence_benchmark")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        outcome = importlib.import_module("remetheon.research.pnp_outcome_engine")
        for name, public, alias in (
            ("pnp_recursive_frontier", "family", "hub_family"),
            ("pnp_algebra_frontier", "xor_block", "xor_block"),
        ):
            canonical = importlib.import_module("remetheon.research." + name)
            legacy = importlib.import_module("math" + "os.research." + name)
            self.assertIs(legacy, canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
            for attr in (public, "run", "main"):
                self.assertIs(getattr(legacy, attr), getattr(canonical, attr))
            self.assertIs(getattr(benchmark, alias), getattr(canonical, public))
            self.assertIs(canonical.Budget, kernel.Budget)
            self.assertIs(canonical.Exhausted, kernel.Exhausted)
            self.assertIs(canonical.checkpoint, outcome.checkpoint)

    def test_external_satlib_canonical_identity(self):
        names = ("pnp_external_satlib", "pnp_external_satlib_reference",
                 "pnp_external_satlib_frontier")
        engine, reference, frontier = [importlib.import_module("remetheon.research." + n)
                                       for n in names]
        for name, canonical in zip(names, (engine, reference, frontier)):
            with self.subTest(name=name):
                legacy = importlib.import_module("math" + "os.research." + name)
                self.assertIs(legacy, canonical)
                self.assertEqual(canonical.__package__, "remetheon.research")
        self.assertIs(frontier.corpus, engine)
        self.assertIs(frontier.refs, reference)
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        self.assertIs(engine.Budget, kernel.Budget)
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertEqual(engine.MANIFEST, ROOT / ("math" + "os") / "research" /
                         "pnp_external_satlib_manifest.json")
        self.assertEqual(frontier.SCHEMA, "mathos-pnp-external-satlib-audit/2")
        for name in ("pnp_coloring_external",
                     "pnp_focused_sat_external",
                     "pnp_indexed_rup_external",
                     "pnp_domain_first_external",
                     "pnp_bucket_cdcl_external",
                     "pnp_color_domain_external"):
            consumer = importlib.import_module("remetheon.research." + name)
            self.assertIs(consumer.corpus, engine)
            self.assertIs(consumer.refs, reference)

    def test_adaptive_decision_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_adaptive_decision")
        frontier = importlib.import_module("remetheon.research.pnp_adaptive_frontier")
        for name, canonical in (("pnp_adaptive_decision", engine),
                                ("pnp_adaptive_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        scheduler = importlib.import_module("remetheon.research.pnp_evidence_scheduler")
        self.assertIs(engine.Budget, kernel.Budget)
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.execute, scheduler.execute)
        self.assertIs(engine.replay, scheduler.replay)
        self.assertIs(frontier.solve, engine.solve)
        self.assertIs(frontier.verify_report, engine.verify_report)
        self.assertEqual(engine.SCHEMA, "mathos-pnp-adaptive-decision/1")
        self.assertEqual(frontier.SCHEMA, "mathos-pnp-adaptive-frontier/1")
        satlib = importlib.import_module("remetheon.research.pnp_external_satlib_frontier")
        self.assertIs(satlib.v16, engine)
        self.assertIs(satlib.certificate_bytes, frontier.certificate_bytes)

    def test_certified_learning_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_certified_learning")
        frontier = importlib.import_module("remetheon.research.pnp_learning_frontier")
        for name, canonical in (("pnp_certified_learning", engine),
                                ("pnp_learning_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        scheduler = importlib.import_module("remetheon.research.pnp_evidence_scheduler")
        resolution = importlib.import_module("remetheon.research.pnp_resolution_refutation")
        adaptive = importlib.import_module("remetheon.research.pnp_adaptive_decision")
        adaptive_frontier = importlib.import_module("remetheon.research.pnp_adaptive_frontier")
        unified = importlib.import_module("remetheon.research.pnp_unified_discovery_frontier_v18")
        self.assertIs(engine.Budget, kernel.Budget)
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.propose, resolution.propose)
        self.assertIs(engine.verify, resolution.verify)
        self.assertIs(engine.execute, scheduler.execute)
        self.assertIs(engine.replay, scheduler.replay)
        self.assertIs(frontier.solve, engine.solve)
        self.assertIs(frontier.verify_hybrid, engine.verify_hybrid)
        self.assertIs(adaptive.verify_lemma, engine.verify_lemma)
        self.assertIs(adaptive_frontier.reference, frontier.reference)
        self.assertIs(adaptive_frontier.hybrid, engine.solve)
        self.assertIs(unified.hybrid, engine.solve)

    def test_proof_abstraction_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_proof_abstraction")
        frontier = importlib.import_module("remetheon.research.pnp_abstraction_frontier")
        for name, canonical in (("pnp_proof_abstraction", engine),
                                ("pnp_abstraction_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        resolution = importlib.import_module("remetheon.research.pnp_resolution_refutation")
        adaptive = importlib.import_module("remetheon.research.pnp_adaptive_decision")
        satlib = importlib.import_module("remetheon.research.pnp_external_satlib")
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.verify_resolution, resolution.verify)
        self.assertIs(frontier.compress, engine.compress)
        self.assertIs(frontier.verify_embedding, engine.verify_embedding)
        self.assertIs(frontier.find_embedding, engine.find_embedding)
        self.assertIs(adaptive.abstraction, engine)
        self.assertIs(satlib._original_clauses, engine._original_clauses)

    def test_proof_library_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_proof_library")
        frontier = importlib.import_module("remetheon.research.pnp_library_frontier")
        for name, canonical in (("pnp_proof_library", engine),
                                ("pnp_library_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        abstraction = importlib.import_module("remetheon.research.pnp_proof_abstraction")
        satlib = importlib.import_module("remetheon.research.pnp_external_satlib")
        native = importlib.import_module("remetheon.research.pnp_native_xor_conflict")
        unified = importlib.import_module("remetheon.research.pnp_unified_discovery_v18")
        self.assertIs(engine.Budget, kernel.Budget)
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.verify_template, abstraction.verify_template)
        self.assertIs(engine._original_clauses, abstraction._original_clauses)
        for name in ("Index", "reuse", "reconstruct", "verify_certificate"):
            self.assertIs(getattr(frontier, name), getattr(engine, name))
            self.assertIs(getattr(unified, name), getattr(engine, name))
        self.assertIs(satlib.rup, engine.rup)
        self.assertIs(native.rup, engine.rup)

    def test_knowledge_library_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_knowledge_library")
        frontier = importlib.import_module("remetheon.research.pnp_knowledge_frontier")
        for name, canonical in (("pnp_knowledge_library", engine),
                                ("pnp_knowledge_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        abstraction = importlib.import_module("remetheon.research.pnp_proof_abstraction")
        benchmark = importlib.import_module("remetheon.research.pnp_evidence_benchmark")
        self.assertIs(engine.Budget, kernel.Budget)
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.digest, benchmark.digest)
        for name in ("verify_template", "verify_embedding", "find_embedding"):
            self.assertIs(getattr(engine, name), getattr(abstraction, name))
        for name in ("build", "verify_library", "query", "verify_query",
                     "strengthen", "verify_strengthening", "budget"):
            self.assertIs(getattr(frontier, name), getattr(engine, name))
        analogy = importlib.import_module("math" + "os.research.pnp_analogy")
        semantic = importlib.import_module("math" + "os.research.pnp_semantic_implication")
        self.assertIs(analogy.verify_strengthening, engine.verify_strengthening)
        self.assertIs(semantic.budget, engine.budget)

    def test_certified_analogy_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_analogy")
        frontier = importlib.import_module("remetheon.research.pnp_analogy_frontier")
        for name, canonical in (("pnp_analogy", engine),
                                ("pnp_analogy_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        abstraction = importlib.import_module("remetheon.research.pnp_proof_abstraction")
        knowledge = importlib.import_module("remetheon.research.pnp_knowledge_library")
        knowledge_frontier = importlib.import_module("remetheon.research.pnp_knowledge_frontier")
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.verify_template, abstraction.verify_template)
        self.assertIs(engine.verify_strengthening, knowledge.verify_strengthening)
        self.assertIs(engine.budget, knowledge.budget)
        self.assertIs(frontier.audit_v16, knowledge_frontier.audit)
        for name in ("query_strengthened", "verify_query_strengthened", "find_strengthening"):
            self.assertIs(getattr(frontier, name), getattr(engine, name))
        for name in ("pnp_semantic_implication", "pnp_guided_inference", "pnp_semantic_frontier"):
            consumer = importlib.import_module("math" + "os.research." + name)
            self.assertIs(consumer.query_strengthened, engine.query_strengthened)
            self.assertIs(consumer.verify_query_strengthened, engine.verify_query_strengthened)

    def test_semantic_implication_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_semantic_implication")
        frontier = importlib.import_module("remetheon.research.pnp_semantic_frontier")
        for name, canonical in (("pnp_semantic_implication", engine),
                                ("pnp_semantic_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        portfolio = importlib.import_module("remetheon.research.pnp_unified_portfolio")
        analogy = importlib.import_module("remetheon.research.pnp_analogy")
        analogy_frontier = importlib.import_module("remetheon.research.pnp_analogy_frontier")
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.fingerprint, portfolio.fingerprint)
        self.assertIs(engine.query_strengthened, analogy.query_strengthened)
        self.assertIs(engine.verify_query_strengthened, analogy.verify_query_strengthened)
        self.assertIs(frontier.audit_v17, analogy_frontier.audit)
        for name in ("transfer", "verify_transfer"):
            self.assertIs(getattr(frontier, name), getattr(engine, name))
        guarded = importlib.import_module("math" + "os.research.pnp_guarded_paths")
        guided = importlib.import_module("math" + "os.research.pnp_guided_inference")
        guided_frontier = importlib.import_module("math" + "os.research.pnp_guided_frontier")
        self.assertIs(guarded.closure, engine.closure)
        self.assertIs(guarded.replay_closure, engine.replay_closure)
        self.assertIs(guided._base, engine._base)
        self.assertIs(guided_frontier.transfer, engine.transfer)
        self.assertIs(guided_frontier.verify_transfer, engine.verify_transfer)
        self.assertIs(guided_frontier.audit_v18, frontier.audit)

    def test_guided_inference_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_guided_inference")
        frontier = importlib.import_module("remetheon.research.pnp_guided_frontier")
        for name, canonical in (("pnp_guided_inference", engine),
                                ("pnp_guided_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        portfolio = importlib.import_module("remetheon.research.pnp_unified_portfolio")
        semantic = importlib.import_module("remetheon.research.pnp_semantic_implication")
        semantic_frontier = importlib.import_module("remetheon.research.pnp_semantic_frontier")
        knowledge = importlib.import_module("remetheon.research.pnp_knowledge_library")
        analogy = importlib.import_module("remetheon.research.pnp_analogy")
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.fingerprint, portfolio.fingerprint)
        self.assertIs(engine._base, semantic._base)
        self.assertIs(engine.budget, knowledge.budget)
        self.assertIs(engine.query_strengthened, analogy.query_strengthened)
        self.assertIs(engine.verify_query_strengthened, analogy.verify_query_strengthened)
        self.assertIs(frontier.audit_v18, semantic_frontier.audit)
        for name in ("investigate", "verify_investigation"):
            self.assertIs(getattr(frontier, name), getattr(engine, name))
        for name in ("pnp_cross_model_frontier", "pnp_growing_width_frontier", "pnp_inference_complexity"):
            consumer = importlib.import_module("math" + "os.research." + name)
            self.assertIs(consumer.derive, engine.derive)
            self.assertIs(consumer.replay, engine.replay)

    def test_guarded_paths_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_guarded_paths")
        frontier = importlib.import_module("remetheon.research.pnp_guarded_paths_frontier")
        for name, canonical in (("pnp_guarded_paths", engine),
                                ("pnp_guarded_paths_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        semantic = importlib.import_module("remetheon.research.pnp_semantic_implication")
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.verify_certificate, proof.verify_certificate)
        self.assertIs(engine.closure, semantic.closure)
        self.assertIs(engine.replay_closure, semantic.replay_closure)
        self.assertIs(frontier.solve, engine.solve)
        self.assertIs(frontier.verify_recipe, engine.verify_recipe)
        self.assertEqual(engine.SCHEMA, "mathos-pnp-guarded-paths/1")
        self.assertEqual(engine.GUARD_CAP, 64)
        for name in ("pnp_guarded_library_portfolio", "pnp_budget_scheduler"):
            consumer = importlib.import_module("math" + "os.research." + name)
            self.assertIs(consumer.guarded_prefix, engine.guarded_prefix)
            self.assertIs(consumer.verify_prefix, engine.verify_prefix)
        for name in ("pnp_learned_gate_frontier", "pnp_budget_scheduler_frontier",
                     "pnp_guarded_library_portfolio_frontier"):
            consumer = importlib.import_module("math" + "os.research." + name)
            self.assertIs(consumer.guarded, engine.solve)
            self.assertIs(consumer.verify_guarded, engine.verify_recipe)
            self.assertIs(consumer.previous_splits, frontier.splits)
            self.assertIs(consumer.guarded_controls, frontier.controls)

    def test_guarded_library_portfolio_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_guarded_library_portfolio")
        frontier = importlib.import_module("remetheon.research.pnp_guarded_library_portfolio_frontier")
        for name, canonical in (("pnp_guarded_library_portfolio", engine),
                                ("pnp_guarded_library_portfolio_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        guarded = importlib.import_module("remetheon.research.pnp_guarded_paths")
        guarded_frontier = importlib.import_module("remetheon.research.pnp_guarded_paths_frontier")
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.guarded_prefix, guarded.guarded_prefix)
        self.assertIs(engine.verify_prefix, guarded.verify_prefix)
        for name in ("reuse", "reconstruct", "verify_certificate"):
            self.assertIs(getattr(engine, name), getattr(proof, name))
        self.assertIs(frontier.solve, engine.solve)
        self.assertIs(frontier.verify_portfolio, engine.verify)
        self.assertIs(frontier.guarded, guarded.solve)
        self.assertIs(frontier.verify_guarded, guarded.verify_recipe)
        self.assertIs(frontier.previous_splits, guarded_frontier.splits)
        self.assertIs(frontier.guarded_controls, guarded_frontier.controls)
        self.assertEqual(engine.SCHEMA, "mathos-pnp-guarded-library-portfolio/1")
        self.assertEqual(frontier.ARMS, ("library", "guarded", "sequential", "cooperative"))

    def test_budget_scheduler_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_budget_scheduler")
        frontier = importlib.import_module("remetheon.research.pnp_budget_scheduler_frontier")
        for name, canonical in (("pnp_budget_scheduler", engine),
                                ("pnp_budget_scheduler_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        guarded = importlib.import_module("remetheon.research.pnp_guarded_paths")
        abstraction = importlib.import_module("remetheon.research.pnp_proof_abstraction")
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine._original_clauses, abstraction._original_clauses)
        self.assertIs(engine.guarded_prefix, guarded.guarded_prefix)
        self.assertIs(engine.verify_prefix, guarded.verify_prefix)
        for name in ("reuse", "reconstruct", "verify_certificate"):
            self.assertIs(getattr(engine, name), getattr(proof, name))
        self.assertIs(frontier.solve, engine.solve)
        self.assertIs(frontier.verify_schedule, engine.verify)
        self.assertIs(frontier.POLICIES, engine.POLICIES)
        self.assertEqual(engine.SCHEMA, "mathos-pnp-budget-scheduler/1")
        self.assertEqual(engine.POLICIES, ("raw_first", "augmented_first", "adaptive"))
        gate = importlib.import_module("math" + "os.research.pnp_learned_gate")
        gate_frontier = importlib.import_module("math" + "os.research.pnp_learned_gate_frontier")
        self.assertIs(gate.gate_bucket, engine.gate_bucket)
        self.assertIs(gate_frontier.solve, engine.solve)
        self.assertIs(gate_frontier.verify_schedule, engine.verify)
        self.assertIs(gate_frontier.gate_bucket, engine.gate_bucket)
        self.assertIs(gate_frontier.audit_prior, frontier.audit)
        self.assertIs(gate_frontier.snapshot, frontier.snapshot)

    def test_learned_gate_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_learned_gate")
        frontier = importlib.import_module("remetheon.research.pnp_learned_gate_frontier")
        for name, canonical in (("pnp_learned_gate", engine),
                                ("pnp_learned_gate_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        scheduler = importlib.import_module("remetheon.research.pnp_budget_scheduler")
        scheduler_frontier = importlib.import_module("remetheon.research.pnp_budget_scheduler_frontier")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        self.assertIs(engine.gate_bucket, scheduler.gate_bucket)
        self.assertIs(frontier.gate_bucket, scheduler.gate_bucket)
        self.assertIs(frontier.solve, scheduler.solve)
        self.assertIs(frontier.verify_schedule, scheduler.verify)
        self.assertIs(frontier.audit_prior, scheduler_frontier.audit)
        self.assertIs(frontier.snapshot, scheduler_frontier.snapshot)
        self.assertIs(frontier.Budget, kernel.Budget)
        self.assertIs(frontier.Index, proof.Index)
        self.assertIs(frontier.learn, engine.learn)
        self.assertIs(frontier.validate_gate, engine.validate)
        self.assertEqual(engine.TRAIN_MIN, 6)
        self.assertEqual(engine.DISCOVERY_MIN, 3)
        self.assertEqual(frontier.ARMS, ("guarded", "ungated", "gated"))

    def test_adaptive_library_retrieval_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_library_adaptive")
        frontier = importlib.import_module("remetheon.research.pnp_library_adaptive_frontier")
        for name, canonical in (("pnp_library_adaptive", engine),
                                ("pnp_library_adaptive_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        abstraction = importlib.import_module("remetheon.research.pnp_proof_abstraction")
        library_frontier = importlib.import_module("remetheon.research.pnp_library_frontier")
        ablation = importlib.import_module("remetheon.research.pnp_library_ablation")
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine._original_clauses, abstraction._original_clauses)
        for name in ("mapped", "variables", "reconstruct", "verify_certificate"):
            self.assertIs(getattr(engine, name), getattr(proof, name))
        self.assertIs(frontier.Budget, kernel.Budget)
        self.assertIs(frontier.Index, proof.Index)
        self.assertIs(frontier.adaptive_reuse, engine.adaptive_reuse)
        self.assertIs(frontier.audit_v17, library_frontier.audit)
        self.assertIs(frontier.independent_replay, ablation.independent_replay)
        self.assertEqual(frontier.STEPS, 4_000_000)
        self.assertEqual(frontier.ARMS, ("exact", "subsumption", "adaptive_exact", "adaptive"))

    def test_library_admission_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_library_admission")
        frontier = importlib.import_module("remetheon.research.pnp_library_admission_frontier")
        for name, canonical in (("pnp_library_admission", engine),
                                ("pnp_library_admission_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        abstraction = importlib.import_module("remetheon.research.pnp_proof_abstraction")
        benchmark = importlib.import_module("remetheon.research.pnp_evidence_benchmark")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        ablation = importlib.import_module("remetheon.research.pnp_library_ablation")
        self.assertIs(engine._original_clauses, abstraction._original_clauses)
        self.assertIs(engine.verify_certificate, proof.verify_certificate)
        self.assertIs(engine.Index, proof.Index)
        self.assertIs(engine.digest, benchmark.digest)
        self.assertIs(engine.independent_replay, ablation.independent_replay)
        self.assertIs(frontier.Budget, kernel.Budget)
        self.assertIs(frontier.admit, engine.admit)
        self.assertEqual((engine.MAX_NEW, engine.MAX_PREFIX, engine.MAX_GUARDS), (24, 64, 48))
        self.assertEqual(frontier.STEPS, 4_000_000)
        for name in ("pnp_guarded_paths_frontier", "pnp_learned_gate_frontier",
                     "pnp_budget_scheduler_frontier", "pnp_guarded_library_portfolio_frontier"):
            consumer = importlib.import_module("remetheon.research." + name)
            self.assertIs(consumer.admit, engine.admit)
            self.assertIs(consumer.generate, frontier.generate)
            self.assertIs(consumer.prior_admission, frontier.splits)

    def test_library_canonicalization_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_library_canonical")
        frontier = importlib.import_module("remetheon.research.pnp_library_canonical_frontier")
        for name, canonical in (("pnp_library_canonical", engine),
                                ("pnp_library_canonical_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        benchmark = importlib.import_module("remetheon.research.pnp_evidence_benchmark")
        admission = importlib.import_module("remetheon.research.pnp_library_admission")
        self.assertIs(engine.mapped, proof.mapped)
        self.assertIs(engine.verify_certificate, proof.verify_certificate)
        self.assertIs(engine.digest, benchmark.digest)
        self.assertIs(frontier.compact, engine.compact)
        self.assertIs(frontier.admit, admission.admit)
        self.assertEqual(engine.ORBIT_CAP, 8192)
        self.assertEqual(frontier.ARMS, ("base", "base_compact", "expanded", "expanded_compact"))
        for name in ("pnp_learned_gate_frontier", "pnp_guarded_paths_frontier",
                     "pnp_budget_scheduler_frontier", "pnp_guarded_library_portfolio_frontier"):
            consumer = importlib.import_module("remetheon.research." + name)
            self.assertIs(consumer.compact, engine.compact)
        orbit = importlib.import_module("math" + "os.research.pnp_library_orbit_split")
        for name in ("canonical", "signature", "witness", "verify_equivalence"):
            self.assertIs(getattr(orbit, name), getattr(engine, name))

    def test_library_orbit_split_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_library_orbit_split")
        frontier = importlib.import_module("remetheon.research.pnp_library_orbit_split_frontier")
        for name, canonical in (("pnp_library_orbit_split", engine),
                                ("pnp_library_orbit_split_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        benchmark = importlib.import_module("remetheon.research.pnp_evidence_benchmark")
        compaction = importlib.import_module("remetheon.research.pnp_library_canonical")
        self.assertIs(engine.normalize, kernel.normalize)
        self.assertIs(engine.digest, benchmark.digest)
        for name in ("canonical", "signature", "witness", "verify_equivalence"):
            self.assertIs(getattr(engine, name), getattr(compaction, name))
        self.assertIs(frontier.Registry, engine.Registry)
        self.assertIs(frontier.select, engine.select)
        self.assertIs(frontier.compact, compaction.compact)
        self.assertEqual(frontier.SEED, 171203)
        self.assertEqual(frontier.ARMS, ("base", "base_compact", "expanded",
                                         "expanded_compact", "base_memo", "expanded_compact_memo"))
        for name in ("pnp_learned_gate_frontier", "pnp_guarded_paths_frontier",
                     "pnp_budget_scheduler_frontier", "pnp_guarded_library_portfolio_frontier"):
            consumer = importlib.import_module("remetheon.research." + name)
            self.assertIs(consumer.Registry, engine.Registry)
            self.assertIs(consumer.select, engine.select)
        failure = importlib.import_module("math" + "os.research.pnp_library_failure_cones_frontier")
        self.assertIs(failure.audit_prior, frontier.audit)
        self.assertIs(failure.snapshots, frontier.snapshots)

    def test_library_incidence_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_library_incidence")
        frontier = importlib.import_module("remetheon.research.pnp_library_incidence_frontier")
        for name, canonical in (("pnp_library_incidence", engine),
                                ("pnp_library_incidence_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        abstraction = importlib.import_module("remetheon.research.pnp_proof_abstraction")
        admission = importlib.import_module("remetheon.research.pnp_library_admission")
        benchmark = importlib.import_module("remetheon.research.pnp_evidence_benchmark")
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine._original_clauses, abstraction._original_clauses)
        for name in ("find", "mapped", "reconstruct", "verify_certificate"):
            self.assertIs(getattr(engine, name), getattr(proof, name))
        self.assertIs(frontier.Index, proof.Index)
        self.assertIs(frontier.indexed_reuse, engine.indexed_reuse)
        self.assertIs(frontier.admit, admission.admit)
        self.assertIs(frontier.digest, benchmark.digest)
        self.assertEqual(engine.PAIR_CAP, 4096)
        self.assertEqual(frontier.SEED, 171003)
        self.assertEqual(frontier.ARMS, ("base_plain", "base_indexed",
                                         "expanded_plain", "expanded_indexed"))

    def test_library_failure_cones_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_library_failure_cones")
        frontier = importlib.import_module("remetheon.research.pnp_library_failure_cones_frontier")
        for name, canonical in (("pnp_library_failure_cones", engine),
                                ("pnp_library_failure_cones_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        abstraction = importlib.import_module("remetheon.research.pnp_proof_abstraction")
        resolution = importlib.import_module("remetheon.research.pnp_resolution_refutation")
        compaction = importlib.import_module("remetheon.research.pnp_library_canonical")
        orbit = importlib.import_module("remetheon.research.pnp_library_orbit_split")
        orbit_frontier = importlib.import_module("remetheon.research.pnp_library_orbit_split_frontier")
        self.assertIs(engine.Budget, kernel.Budget)
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.propose, resolution.propose)
        self.assertIs(engine.verify, resolution.verify)
        self.assertIs(engine.compress, abstraction.compress)
        self.assertIs(engine.verify_embedding, abstraction.verify_embedding)
        self.assertIs(engine.verify_certificate, proof.verify_certificate)
        self.assertIs(engine.canonical, compaction.canonical)
        for name in ("discover", "source_cones", "matched_snapshots"):
            self.assertIs(getattr(frontier, name), getattr(engine, name))
        self.assertIs(frontier.Registry, orbit.Registry)
        self.assertIs(frontier.select, orbit.select)
        self.assertIs(frontier.audit_prior, orbit_frontier.audit)
        self.assertIs(frontier.snapshots, orbit_frontier.snapshots)
        self.assertEqual(engine.CAP, 12)
        self.assertEqual(frontier.SEED, 171303)
        self.assertEqual(frontier.ARMS, ("base", "failure", "success"))

    def test_library_lemma_macros_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_library_lemma_macros")
        frontier = importlib.import_module("remetheon.research.pnp_library_lemma_macros_frontier")
        for name, canonical in (("pnp_library_lemma_macros", engine),
                                ("pnp_library_lemma_macros_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        compaction = importlib.import_module("remetheon.research.pnp_library_canonical")
        benchmark = importlib.import_module("remetheon.research.pnp_evidence_benchmark")
        admission = importlib.import_module("remetheon.research.pnp_library_admission")
        orbit = importlib.import_module("remetheon.research.pnp_library_orbit_split")
        for name in ("clause", "mapped", "verify_certificate", "canonical_structure"):
            self.assertIs(getattr(engine, name), getattr(proof, name))
        self.assertIs(engine.canonical, compaction.canonical)
        self.assertIs(engine.digest, benchmark.digest)
        self.assertIs(frontier.build, engine.build)
        self.assertIs(frontier.Index, proof.Index)
        self.assertIs(frontier.admit, admission.admit)
        self.assertIs(frontier.compact, compaction.compact)
        self.assertIs(frontier.Registry, orbit.Registry)
        self.assertIs(frontier.select, orbit.select)
        self.assertEqual((engine.PER_LEVEL, engine.ATTEMPT_CAP, engine.MAX_SUPPORT), (6, 2048, 9))
        self.assertEqual(frontier.SEED, 171503)
        self.assertEqual(frontier.ARMS, ("baseline", "level_one", "level_two"))

    def test_library_guard_refinement_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_library_guard_refinement")
        frontier = importlib.import_module("remetheon.research.pnp_library_guard_refinement_frontier")
        for name, canonical in (("pnp_library_guard_refinement", engine),
                                ("pnp_library_guard_refinement_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        resolution = importlib.import_module("remetheon.research.pnp_resolution_refutation")
        benchmark = importlib.import_module("remetheon.research.pnp_evidence_benchmark")
        ablation = importlib.import_module("remetheon.research.pnp_library_ablation")
        for name in ("counterexample", "verify_certificate", "clause", "mapped"):
            self.assertIs(getattr(engine, name), getattr(proof, name))
        self.assertIs(engine.Budget, kernel.Budget)
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.propose, resolution.propose)
        self.assertIs(engine.verify, resolution.verify)
        self.assertIs(engine.digest, benchmark.digest)
        self.assertIs(engine.independent_replay, ablation.independent_replay)
        self.assertIs(frontier.refine_library, engine.refine_library)
        self.assertEqual(engine.REFINE_STEPS, 4_000_000)
        self.assertEqual(frontier.SEED, 171403)
        self.assertEqual(frontier.ARMS, ("baseline", "replay_only", "repair"))
        for name in ("pnp_learned_gate_frontier", "pnp_guarded_paths_frontier",
                     "pnp_budget_scheduler_frontier", "pnp_library_lemma_macros_frontier",
                     "pnp_guarded_library_portfolio_frontier"):
            consumer = importlib.import_module("remetheon.research." + name)
            self.assertIs(consumer.refine_library, engine.refine_library)

    def test_library_memo_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_library_memo")
        frontier = importlib.import_module("remetheon.research.pnp_library_memo_frontier")
        for name, canonical in (("pnp_library_memo", engine),
                                ("pnp_library_memo_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        abstraction = importlib.import_module("remetheon.research.pnp_proof_abstraction")
        admission = importlib.import_module("remetheon.research.pnp_library_admission")
        benchmark = importlib.import_module("remetheon.research.pnp_evidence_benchmark")
        orbit_frontier = importlib.import_module("remetheon.research.pnp_library_orbit_split_frontier")
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine._original_clauses, abstraction._original_clauses)
        for name in ("variables", "mapped", "verify_certificate", "reconstruct"):
            self.assertIs(getattr(engine, name), getattr(proof, name))
        self.assertIs(frontier.Index, proof.Index)
        self.assertIs(frontier.memo_reuse, engine.memo_reuse)
        self.assertIs(orbit_frontier.memo_reuse, engine.memo_reuse)
        self.assertIs(frontier.admit, admission.admit)
        self.assertIs(frontier.digest, benchmark.digest)
        self.assertEqual(engine.CACHE_CAP, 4096)
        self.assertEqual(frontier.SEED, 17903)
        self.assertEqual(frontier.ARMS, ("base_plain", "base_memo",
                                         "expanded_plain", "expanded_memo"))

    def test_library_ablation_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_library_ablation")
        self.assertIs(importlib.import_module("math" + "os.research.pnp_library_ablation"), engine)
        self.assertEqual(engine.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        benchmark = importlib.import_module("remetheon.research.pnp_evidence_benchmark")
        frontier = importlib.import_module("remetheon.research.pnp_library_frontier")
        self.assertIs(engine.Budget, kernel.Budget)
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.Index, proof.Index)
        self.assertIs(engine.reuse, proof.reuse)
        self.assertIs(engine.digest, benchmark.digest)
        self.assertIs(engine.audit_v17, frontier.audit)
        self.assertEqual(engine.NEW_SEED, 17103)
        self.assertEqual(engine.STEPS, 4_000_000)
        self.assertEqual(len(engine.ARMS), 8)
        for name in ("pnp_library_failure_cones",
                     "pnp_library_admission",
                     "pnp_library_guard_refinement",
                     "pnp_library_lemma_macros",
                     "pnp_library_memo_frontier",
                     "pnp_library_adaptive_frontier",
                     "pnp_learned_gate_frontier",
                     "pnp_guarded_paths_frontier",
                     "pnp_library_canonical_frontier",
                     "pnp_library_admission_frontier",
                     "pnp_library_incidence_frontier",
                     "pnp_budget_scheduler_frontier",
                     "pnp_library_orbit_split_frontier",
                     "pnp_library_lemma_macros_frontier",
                     "pnp_library_failure_cones_frontier",
                     "pnp_library_guard_refinement_frontier",
                     "pnp_guarded_library_portfolio_frontier"):
            consumer = importlib.import_module("remetheon.research." + name)
            self.assertIs(consumer.independent_replay, engine.independent_replay)

    def test_implication_paths_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_implication_paths")
        frontier = importlib.import_module("remetheon.research.pnp_implication_paths_frontier")
        for name, canonical in (("pnp_implication_paths", engine),
                                ("pnp_implication_paths_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        ablation = importlib.import_module("remetheon.research.pnp_library_ablation")
        self.assertIs(engine.validate, kernel.validate)
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.verify_certificate, proof.verify_certificate)
        self.assertIs(frontier.Budget, kernel.Budget)
        self.assertIs(frontier.two_sat, kernel.two_sat)
        self.assertIs(frontier.independent_replay, ablation.independent_replay)
        self.assertIs(frontier.oracle, ablation.oracle)
        for name in ("propose", "verify_paths", "binary_clauses"):
            self.assertIs(getattr(frontier, name), getattr(engine, name))
        self.assertEqual(frontier.SEED, 17303)
        self.assertEqual(frontier.STEPS, 4_000_000)
        self.assertEqual(frontier.ARMS, ("exact", "subsumption", "paths"))
        guarded = importlib.import_module("remetheon.research.pnp_guarded_paths")
        composite = importlib.import_module("math" + "os.research.pnp_composite_paths")
        for consumer in (guarded, composite):
            self.assertIs(consumer.paths, engine.propose)
            self.assertIs(consumer.verify_paths, engine.verify_paths)
        for name in ("pnp_guarded_paths_frontier", "pnp_learned_gate_frontier",
                     "pnp_budget_scheduler_frontier", "pnp_library_orbit_split_frontier"):
            consumer = importlib.import_module("remetheon.research." + name)
            self.assertIs(consumer.prior_paths, frontier.fresh_cases)
            self.assertIs(consumer.path_controls, frontier.controls)

    def test_signed_horn_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_signed_horn")
        frontier = importlib.import_module("remetheon.research.pnp_signed_horn_frontier")
        for name, canonical in (("pnp_signed_horn", engine),
                                ("pnp_signed_horn_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        ablation = importlib.import_module("remetheon.research.pnp_library_ablation")
        self.assertIs(engine.validate, kernel.validate)
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.verify_certificate, proof.verify_certificate)
        self.assertIs(frontier.Budget, kernel.Budget)
        self.assertIs(frontier.independent_replay, ablation.independent_replay)
        self.assertIs(frontier.oracle, ablation.oracle)
        self.assertIs(frontier.propose, engine.propose)
        self.assertIs(frontier.verify_trace, engine.verify_trace)
        self.assertEqual(frontier.SEED, 17403)
        self.assertEqual(frontier.STEPS, 4_000_000)
        self.assertEqual(frontier.ARMS, ("exact", "subsumption", "horn_subset", "signed_horn"))
        for name in ("pnp_library_memo_frontier",
                     "pnp_learned_gate_frontier",
                     "pnp_guarded_paths_frontier",
                     "pnp_library_canonical_frontier",
                     "pnp_library_incidence_frontier",
                     "pnp_budget_scheduler_frontier",
                     "pnp_library_orbit_split_frontier",
                     "pnp_library_lemma_macros_frontier",
                     "pnp_library_failure_cones_frontier",
                     "pnp_library_guard_refinement_frontier",
                     "pnp_guarded_library_portfolio_frontier"):
            consumer = importlib.import_module("remetheon.research." + name)
            self.assertIs(consumer.prior_horn, frontier.fresh)
        portfolio = importlib.import_module("math" + "os.research.pnp_schema_portfolio_frontier")
        self.assertIs(portfolio.prior_horn, frontier.fresh)

    def test_composite_paths_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_composite_paths")
        frontier = importlib.import_module("remetheon.research.pnp_composite_paths_frontier")
        for name, canonical in (("pnp_composite_paths", engine),
                                ("pnp_composite_paths_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        paths = importlib.import_module("remetheon.research.pnp_implication_paths")
        ablation = importlib.import_module("remetheon.research.pnp_library_ablation")
        self.assertIs(engine.validate, kernel.validate)
        self.assertIs(engine.Exhausted, kernel.Exhausted)
        self.assertIs(engine.verify_certificate, proof.verify_certificate)
        self.assertIs(engine.paths, paths.propose)
        self.assertIs(engine.verify_paths, paths.verify_paths)
        self.assertIs(frontier.Budget, kernel.Budget)
        self.assertIs(frontier.independent_replay, ablation.independent_replay)
        self.assertIs(frontier.oracle, ablation.oracle)
        self.assertIs(frontier.propose, engine.propose)
        self.assertIs(frontier.verify_recipe, engine.verify_recipe)
        self.assertEqual(frontier.SEED, 17503)
        self.assertEqual(frontier.STEPS, 4_000_000)
        self.assertEqual(frontier.ARMS, ("units", "paths", "composite", "subsumption"))
        self.assertEqual(frontier.HITS, ("verified", "input_empty"))
        guarded = importlib.import_module("remetheon.research.pnp_guarded_paths")
        self.assertIs(guarded.composite, engine.propose)
        self.assertIs(guarded.verify_tail, engine.verify_recipe)
        for name in ("pnp_guarded_library_portfolio", "pnp_budget_scheduler"):
            consumer = importlib.import_module("remetheon.research." + name)
            self.assertIs(consumer.composite, engine.propose)
            self.assertIs(consumer.verify_composite, engine.verify_recipe)
        for name in ("pnp_learned_gate_frontier",
                     "pnp_guarded_paths_frontier",
                     "pnp_budget_scheduler_frontier",
                     "pnp_library_orbit_split_frontier",
                     "pnp_library_lemma_macros_frontier",
                     "pnp_library_failure_cones_frontier",
                     "pnp_library_guard_refinement_frontier",
                     "pnp_guarded_library_portfolio_frontier"):
            consumer = importlib.import_module("remetheon.research." + name)
            self.assertIs(consumer.composite_controls, frontier.controls)
        portfolio = importlib.import_module("math" + "os.research.pnp_schema_portfolio")
        self.assertIs(portfolio.composite, engine.propose)
        self.assertIs(portfolio.verify_recipe, engine.verify_recipe)
        portfolio_frontier = importlib.import_module("math" + "os.research.pnp_schema_portfolio_frontier")
        self.assertIs(portfolio_frontier.prior_splits, frontier.splits)

    def test_schema_portfolio_canonical_identity(self):
        engine = importlib.import_module("remetheon.research.pnp_schema_portfolio")
        frontier = importlib.import_module("remetheon.research.pnp_schema_portfolio_frontier")
        for name, canonical in (("pnp_schema_portfolio", engine),
                                ("pnp_schema_portfolio_frontier", frontier)):
            self.assertIs(importlib.import_module("math" + "os.research." + name), canonical)
            self.assertEqual(canonical.__package__, "remetheon.research")
        kernel = importlib.import_module("remetheon.research.pnp_structural_kernel")
        proof = importlib.import_module("remetheon.research.pnp_proof_library")
        composite = importlib.import_module("remetheon.research.pnp_composite_paths")
        ablation = importlib.import_module("remetheon.research.pnp_library_ablation")
        for name in ("Budget", "Exhausted", "validate"):
            self.assertIs(getattr(engine, name), getattr(kernel, name))
        for name in ("find", "mapped", "verify_certificate", "reuse", "reconstruct"):
            self.assertIs(getattr(engine, name), getattr(proof, name))
        self.assertIs(engine.composite, composite.propose)
        self.assertIs(engine.verify_recipe, composite.verify_recipe)
        self.assertIs(frontier.Budget, kernel.Budget)
        self.assertIs(frontier.independent_replay, ablation.independent_replay)
        self.assertIs(frontier.oracle, ablation.oracle)
        self.assertIs(frontier.solve, engine.solve)
        self.assertIs(frontier.verify, engine.verify)
        self.assertEqual(frontier.SEED, 17603)
        self.assertEqual(frontier.STEPS, 4_000_000)
        self.assertEqual(frontier.ARMS, ("library", "composite", "sequential", "cooperative"))
        admission = importlib.import_module("remetheon.research.pnp_library_admission")
        self.assertIs(admission.verify_portfolio, engine.verify)
        admission_frontier = importlib.import_module("remetheon.research.pnp_library_admission_frontier")
        self.assertIs(admission_frontier.previous_splits, frontier.splits)
        self.assertIs(admission_frontier.solve, engine.solve)
        self.assertIs(admission_frontier.verify, engine.verify)
        for name in ("pnp_library_memo_frontier",
                     "pnp_guarded_paths_frontier",
                     "pnp_learned_gate_frontier",
                     "pnp_library_canonical_frontier",
                     "pnp_library_incidence_frontier",
                     "pnp_library_orbit_split_frontier",
                     "pnp_budget_scheduler_frontier",
                     "pnp_library_lemma_macros_frontier",
                     "pnp_library_guard_refinement_frontier",
                     "pnp_guarded_library_portfolio_frontier",
                     "pnp_library_failure_cones_frontier"):
            consumer = importlib.import_module("remetheon.research." + name)
            self.assertIs(consumer.prior_portfolio, frontier.splits)
            if name != "pnp_library_failure_cones_frontier":
                self.assertIs(consumer.verify, engine.verify)

    def test_finite_prover_namespace(self):
        self.assertFalse((ROOT / ("math" + "osx")).exists())
        module = importlib.import_module("remetheonx.autonomy")
        self.assertEqual(module.__package__, "remetheonx")
        self.assertTrue(module.PROGRAMS.is_file())
        self.assertTrue(module.KNOWN.is_file())

    def test_historical_wire_contract_is_unchanged(self):
        framework = importlib.import_module("remetheon.millennium_omega.framework")
        self.assertEqual(framework.SCHEMA, "math" + "os.millennium_omega/1")
        self.assertEqual(framework.__package__, "remetheon.millennium_omega")


if __name__ == "__main__":
    unittest.main()
