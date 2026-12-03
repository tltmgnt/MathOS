"""Fixtures for read-only consumer inventory; no research execution."""
import ast
import unittest

from tools import legacy_research_consumer_audit as audit


class ConsumerAuditTests(unittest.TestCase):
    def test_explicit_and_relative_imports(self):
        namespace = audit.LEGACY
        path = audit.LEGACY_PATH + "consumer.py"
        source = ("from .alpha import X\n"
                  "from . import (alpha,\n beta as B)\n"
                  f"import {namespace}.beta as b\n"
                  f"from {namespace} import alpha\n")
        rows = audit.scan_python(ast.parse(source), path, {"alpha", "beta"})
        self.assertEqual(set(rows), {(1, "relative-import", "alpha"),
                                     (2, "relative-import", "alpha"),
                                     (2, "relative-import", "beta"),
                                     (4, "absolute-import", "beta"),
                                     (5, "absolute-import", "alpha")})

    def test_canonical_relative_import_is_not_legacy(self):
        rows = audit.scan_python(ast.parse("from .alpha import X"),
                                 "remetheon/research/consumer.py", {"alpha"})
        self.assertEqual(rows, [])

    def test_dynamic_and_unresolved_imports(self):
        source = (f"import_module('{audit.LEGACY}.alpha')\n"
                  "import_module(name)\n"
                  f"from {audit.LEGACY} import *\n"
                  f"import {audit.LEGACY} as research\n"
                  f"import_module('.alpha', '{audit.LEGACY}')\n")
        rows = audit.scan_python(ast.parse(source), "tests/consumer.py", {"alpha"})
        self.assertIn((1, "literal-dynamic-import", "alpha"), rows)
        self.assertIn((2, "unresolved-dynamic-import", None), rows)
        self.assertIn((3, "unresolved-star-import", None), rows)
        self.assertIn((4, "unresolved-package-reference", None), rows)
        self.assertIn((5, "literal-dynamic-import", "alpha"), rows)
        self.assertIn((5, "unresolved-relative-dynamic-import", None), rows)

    def test_text_path_and_module_boundaries(self):
        text = (f"python -m {audit.LEGACY}.alpha\n"
                f"{audit.LEGACY_PATH}beta.py\n"
                f"{audit.LEGACY}.alpha_extra\n"
                "remetheon.research.alpha\n")
        self.assertEqual(audit.scan_text(text, {"alpha", "beta"}),
                         [(1, "literal-reference", "alpha"), (2, "literal-reference", "beta")])


    def test_migrated_structural_kernel_consumers(self):
        names = """
        pnp_adaptive_separators pnp_asymptotic_frontier
        pnp_boolean_lift pnp_boolean_lift_frontier pnp_characteristic
        pnp_characteristic_frontier pnp_component_parity pnp_compositional_frontier
        pnp_conjecture_frontier pnp_convergence pnp_cross_model
        pnp_cross_model_frontier pnp_degree_closure pnp_degree_frontier
        pnp_dual_bounds pnp_dual_degree_frontier pnp_expander_frontier
        pnp_expander_size pnp_field_frontier pnp_field_portfolio
        pnp_general_frontier pnp_generalized_escape pnp_growing_width
        pnp_growing_width_frontier pnp_hypothesis_obligations pnp_hypothesis_synthesis
        pnp_inference_complexity pnp_inference_obstructions pnp_multicharacteristic
        pnp_multicharacteristic_frontier pnp_proof_simulation
        pnp_proof_simulation_frontier pnp_reduction_arena pnp_resolution_algebra
        pnp_semantic_escape pnp_sparse_degree pnp_sparse_degree_frontier
        pnp_symbolic_frontier pnp_transformation_agent pnp_v16_stress
        """.split()
        self.assertEqual(len(set(names)), 40)
        alias = "pnp_structural_kernel"
        for name in names:
            path = audit.LEGACY_PATH + name + ".py"
            with self.subTest(path=path):
                tree = ast.parse((audit.ROOT / path).read_text(encoding="utf-8"))
                self.assertEqual(audit.scan_python(tree, path, {alias}), [])
                imports = [node for node in ast.walk(tree)
                           if isinstance(node, ast.ImportFrom)
                           and node.level == 0
                           and node.module == "remetheon.research." + alias]
                self.assertEqual(len(imports), 1)


    def test_migrated_outcome_engine_consumers(self):
        names = """
        pnp_asymptotic_frontier pnp_barrier_frontier pnp_boolean_lift_frontier
        pnp_characteristic_frontier pnp_compositional_frontier pnp_conjecture_frontier
        pnp_convergence pnp_cross_model_frontier pnp_degree_frontier
        pnp_dual_degree_frontier pnp_expander_frontier pnp_field_frontier
        pnp_general_frontier pnp_growing_width_frontier pnp_hypothesis_obligations
        pnp_hypothesis_synthesis pnp_inference_complexity pnp_multicharacteristic_frontier
        pnp_proof_simulation_frontier pnp_reduction_arena pnp_sparse_degree_frontier
        pnp_symbolic_frontier pnp_v16_stress
        """.split()
        self.assertEqual(len(set(names)), 23)
        alias = "pnp_outcome_engine"
        for name in names:
            path = audit.LEGACY_PATH + name + ".py"
            with self.subTest(path=path):
                tree = ast.parse((audit.ROOT / path).read_text(encoding="utf-8"))
                self.assertEqual(audit.scan_python(tree, path, {alias}), [])
                imports = [node for node in ast.walk(tree)
                           if isinstance(node, ast.ImportFrom)
                           and node.level == 0
                           and node.module == "remetheon.research." + alias]
                self.assertEqual(len(imports), 1)
                self.assertEqual([(item.name, item.asname) for item in imports[0].names],
                                 [("checkpoint", None)])


    def test_migrated_unified_portfolio_consumers(self):
        names = """
        pnp_boolean_lift pnp_characteristic pnp_component_parity
        pnp_cross_model pnp_degree_closure pnp_dual_degree
        pnp_expander_size pnp_field_portfolio pnp_general_frontier
        pnp_growing_width pnp_inference_obstructions pnp_multicharacteristic
        pnp_proof_simulation pnp_proof_simulation_frontier
        pnp_resolution_algebra pnp_sparse_degree
        """.split()
        self.assertEqual(len(set(names)), 16)
        alias = "pnp_unified_portfolio"
        total = 0
        for name in names:
            path = audit.LEGACY_PATH + name + ".py"
            with self.subTest(path=path):
                tree = ast.parse((audit.ROOT / path).read_text(encoding="utf-8"))
                self.assertEqual(audit.scan_python(tree, path, {alias}), [])
                imports = [node for node in ast.walk(tree)
                           if isinstance(node, ast.ImportFrom)
                           and node.level == 0
                           and node.module == "remetheon.research." + alias]
                expected = ([("run", "portfolio"), ("verify_report", None),
                             ("DEFAULT_PLANS", None), ("Slice", None)]
                            if name == "pnp_general_frontier"
                            else [("fingerprint", None)])
                self.assertEqual(len(imports), 2 if name == "pnp_general_frontier" else 1)
                self.assertCountEqual([(item.name, item.asname) for node in imports
                                       for item in node.names], expected)
                total += len(imports)
        self.assertEqual(total, 17)


    def test_migrated_evidence_consumers(self):
        names = """
        pnp_barrier_frontier pnp_boolean_lift_frontier pnp_complexity_barriers
        pnp_conjecture_frontier pnp_conjecture_refinement pnp_cross_model_frontier
        pnp_degree_frontier pnp_expander_frontier pnp_growing_width_frontier
        pnp_hypothesis_obligations pnp_inference_complexity
        pnp_proof_simulation_frontier pnp_symbolic_frontier pnp_symbolic_parity
        pnp_v16_stress
        """.split()
        self.assertEqual(len(set(names)), 15)
        aliases = {"pnp_evidence_benchmark", "pnp_evidence_scheduler",
                   "pnp_failure_synthesis"}
        total = 0
        for name in names:
            path = audit.LEGACY_PATH + name + ".py"
            with self.subTest(path=path):
                tree = ast.parse((audit.ROOT / path).read_text(encoding="utf-8"))
                self.assertEqual(audit.scan_python(tree, path, aliases), [])
                imports = [node for node in ast.walk(tree)
                           if isinstance(node, ast.ImportFrom)
                           and node.level == 0
                           and node.module in {"remetheon.research." + a for a in aliases}]
                expected = {"pnp_evidence_benchmark": [("digest", None)]}
                if name == "pnp_v16_stress":
                    expected.update({
                        "pnp_evidence_scheduler": [("train", None), ("execute", None),
                                                   ("replay", None)],
                        "pnp_failure_synthesis": [("audit", "audit_v13"), ("fresh_cases", None)],
                    })
                self.assertEqual(len(imports), len(expected))
                actual = {node.module.rsplit(".", 1)[-1]:
                          [(item.name, item.asname) for item in node.names]
                          for node in imports}
                self.assertEqual(actual, expected)
                total += len(imports)
        self.assertEqual(total, 17)


    def test_migrated_structural_kernel_test_consumers(self):
        names = """
        adaptive_decision adaptive_separators analogy boolean_lift budget_scheduler
        certified_learning composite_paths convergence cross_model degree_closure
        expander_size field_portfolio generalized_escape guarded_library_portfolio
        guarded_paths guided_inference hypothesis_obligations implication_paths
        inference_complexity learned_gate library_adaptive library_admission
        library_canonical library_failure_cones library_guard_refinement
        library_incidence library_lemma_macros library_memo library_orbit_split
        multicharacteristic proof_abstraction proof_library proof_simulation
        schema_portfolio signed_horn sparse_degree symbolic_parity
        unified_discovery_v18 unified_portfolio v16_stress
        """.split()
        self.assertEqual(len(set(names)), 40)
        alias = "pnp_structural_kernel"
        for name in names:
            path = "tests/test_pnp_" + name + ".py"
            with self.subTest(path=path):
                tree = ast.parse((audit.ROOT / path).read_text(encoding="utf-8"))
                self.assertEqual(audit.scan_python(tree, path, {alias}), [])
                imports = [node for node in ast.walk(tree)
                           if isinstance(node, ast.ImportFrom)
                           and node.level == 0
                           and node.module == "remetheon.research." + alias]
                self.assertEqual(len(imports), 1)


    def test_canonical_evidence_workflow_commands(self):
        names = """
        adaptive-decision-v16 analogy certified-learning guided-inference
        knowledge-library proof-abstraction proof-library-ablation
        proof-library-adaptive proof-library-admission proof-library-budget-scheduler
        proof-library-canonical proof-library-composite proof-library-failure-cones
        proof-library-guard-refinement proof-library-guarded-paths
        proof-library-guarded-portfolio proof-library-incidence
        proof-library-learned-gate proof-library-lemma-macros proof-library-memo
        proof-library-orbit-split proof-library-parameterized proof-library-portfolio
        proof-library-signed-horn proof-library semantic-implication v16-stress
        """.split()
        self.assertEqual(len(set(names)), 27)
        modules = ("pnp_evidence_benchmark", "pnp_evidence_scheduler",
                   "pnp_failure_synthesis")
        for name in names:
            with self.subTest(workflow=name):
                path = audit.ROOT / ".github" / "workflows" / ("pnp-" + name + ".yml")
                lines = path.read_text(encoding="utf-8").splitlines()
                commands = [line.strip().split()[2] for line in lines
                            if line.strip().startswith("python -m ")
                            and "--checkpoint " in line
                            and line.strip().split()[2].rsplit(".", 1)[-1] in modules]
                self.assertEqual(commands, ["remetheon.research." + m for m in modules])

    def test_evidence_cli_help_compatibility(self):
        import subprocess
        import sys

        for name in ("pnp_evidence_benchmark", "pnp_evidence_scheduler",
                     "pnp_failure_synthesis", "pnp_adaptive_frontier",
                     "pnp_analogy_frontier", "pnp_learning_frontier",
                     "pnp_algebra_frontier", "pnp_guided_frontier",
                     "pnp_knowledge_frontier", "pnp_outcome_engine",
                     "pnp_abstraction_frontier", "pnp_library_frontier",
                     "pnp_implication_paths_frontier", "pnp_recursive_frontier",
                     "pnp_semantic_frontier"):
            with self.subTest(module=name):
                results = []
                for prefix in ("remetheon.research", audit.LEGACY):
                    result = subprocess.run(
                        [sys.executable, "-m", prefix + "." + name, "--help"],
                        cwd=audit.ROOT, capture_output=True, text=True, timeout=30,
                        check=False,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("--checkpoint", result.stdout)
                    results.append(result.stdout.replace(prefix + ".", ""))
                self.assertEqual(results[0], results[1])


    def test_canonical_workflow_trigger_coverage(self):
        broad = """
        adaptive-decision-v16 analogy certified-learning guided-inference
        knowledge-library proof-abstraction semantic-implication
        constraint-algebra recursive-frontier
        """.split()
        narrow = """
        proof-library-ablation proof-library-adaptive proof-library-admission
        proof-library-budget-scheduler proof-library-canonical proof-library-composite
        proof-library-failure-cones proof-library-guard-refinement
        proof-library-guarded-paths proof-library-guarded-portfolio
        proof-library-incidence proof-library-learned-gate proof-library-lemma-macros
        proof-library-memo proof-library-orbit-split proof-library-parameterized
        proof-library-portfolio proof-library-signed-horn proof-library v16-stress
        """.split()
        self.assertEqual(len(set(broad + narrow)), 29)
        canonical = "remetheon/research/"
        direct = {canonical + m + ".py" for m in (
            "pnp_evidence_benchmark", "pnp_evidence_scheduler", "pnp_failure_synthesis")}
        events_checked = 0
        for name in broad + narrow:
            with self.subTest(workflow=name):
                path = audit.ROOT / ".github" / "workflows" / ("pnp-" + name + ".yml")
                # These workflows use the same simple, positive quoted paths lists.
                lines = path.read_text(encoding="utf-8").split("permissions:", 1)[0].splitlines()
                events = {}
                for i, line in enumerate(lines):
                    if line not in ("  push:", "  pull_request:"):
                        continue
                    self.assertEqual(lines[i + 1], "    paths:")
                    patterns = []
                    for item in lines[i + 2:]:
                        if not item.startswith("      - '"):
                            break
                        self.assertTrue(item.endswith("'"))
                        patterns.append(item[9:-1])
                    self.assertTrue(patterns)
                    self.assertFalse(any(p.startswith("!") for p in patterns))
                    events[line.strip()[:-1]] = set(patterns)
                expected_events = {"pull_request"}
                if name in broad and name != "adaptive-decision-v16":
                    expected_events.add("push")
                self.assertEqual(set(events), expected_events)
                for patterns in events.values():
                    events_checked += 1
                    if name in broad:
                        self.assertIn(audit.LEGACY_PATH + "pnp_*.py", patterns)
                        self.assertIn(canonical + "pnp_*.py", patterns)
                    else:
                        self.assertTrue(direct <= patterns, direct - patterns)
        self.assertEqual(events_checked, 37)


    def test_canonical_documented_cli_examples(self):
        examples = {
            "ADAPTIVE_DECISION_V16": ["adaptive_frontier"] * 2,
            "ANALOGY_V17": ["analogy_frontier"] * 2,
            "CERTIFIED_LEARNING_V14": ["learning_frontier"] * 2,
            "CONSTRAINT_ALGEBRA_V7": ["algebra_frontier"] * 3,
            "EVIDENCE_BENCHMARK_V11": ["evidence_benchmark"] * 2,
            "EVIDENCE_SCHEDULER_V12": ["evidence_benchmark", "evidence_scheduler",
                                       "evidence_scheduler"],
            "FAILURE_SYNTHESIS_V13": ["evidence_benchmark", "evidence_scheduler",
                                     "failure_synthesis", "failure_synthesis"],
            "GUIDED_INFERENCE_V19": ["guided_frontier"],
            "KNOWLEDGE_LIBRARY_V16": ["knowledge_frontier"] * 2,
            "OUTCOME_ENGINE_V2": ["outcome_engine"] * 3,
            "PROOF_ABSTRACTION_V15": ["abstraction_frontier"] * 2,
            "PROOF_LIBRARY_V17": ["library_frontier"],
            "PROOF_LIBRARY_V17_PARAMETERIZED": ["implication_paths_frontier"],
            "RECURSIVE_FRONTIER_V9": ["recursive_frontier"] * 3,
            "SEMANTIC_IMPLICATION_V18": ["semantic_frontier"],
        }
        total = 0
        for name, modules in examples.items():
            with self.subTest(document=name):
                path = audit.ROOT / "docs" / "research" / ("PNP_" + name + ".md")
                commands = [line.strip().split()[2] for line in
                            path.read_text(encoding="utf-8").splitlines()
                            if line.startswith("    python -m ")
                            and ".research.pnp_" in line.strip().split()[2]]
                self.assertEqual(commands, ["remetheon.research.pnp_" + m for m in modules])
                total += len(commands)
        self.assertEqual(total, 32)


if __name__ == "__main__":
    unittest.main()
