"""Read-only legacy research consumer inventory; never authorizes alias removal."""
import argparse
import ast
from collections import Counter
import importlib.util
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tokenize

from tools import brand_migration as bm
from tools import dynamic_import_resolution as dynamic

LEGACY = bm.OLD + ".research"
LEGACY_PATH = bm.OLD + "/research/"
CANONICAL_PATH = "remetheon/research/"
TEXT_SUFFIXES = {".yml", ".yaml", ".toml", ".ini", ".cfg", ".json", ".md",
                 ".rst", ".txt", ".sh", ".bash", ".js", ".ts", ".html",
                 ".css", ".ps1", ".bat", ".ipynb", ".lean", ".jl", ".rs",
                 ".cpp", ".h", ".c", ".xml", ".csv"}
ROOT = Path(__file__).resolve().parents[1]


def target(module, aliases):
    prefix = LEGACY + "."
    if module.startswith(prefix):
        name = module[len(prefix):].split(".")[0]
        if name in aliases:
            return name
    return None


def resolved(module, package):
    if module.startswith("."):
        return importlib.util.resolve_name(module, package)
    return module


def scan_python(tree, path, aliases):
    """Find explicit imports and literal dynamic imports without executing code."""
    package = ".".join(PurePosixPath(path).parent.parts)
    rows = set()

    def add(node, kind, name=None):
        rows.add((node.lineno, kind, name))

    def module_ref(node, module, kind):
        name = target(module, aliases)
        if name:
            add(node, kind, name)
        elif module in (LEGACY, bm.OLD):
            add(node, "unresolved-package-reference")

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                module_ref(node, item.name, "absolute-import")
        elif isinstance(node, ast.ImportFrom):
            try:
                module = resolved("." * node.level + (node.module or ""), package)
            except (ImportError, ValueError):
                add(node, "unresolved-relative-import")
                continue
            kind = "relative-import" if node.level else "absolute-import"
            if module == LEGACY:
                for item in node.names:
                    if item.name in aliases:
                        add(node, kind, item.name)
                    elif item.name == "*":
                        add(node, "unresolved-star-import")
            elif module == bm.OLD:
                if any(item.name in ("research", "*") for item in node.names):
                    add(node, "unresolved-package-reference")
            else:
                module_ref(node, module, kind)
        elif isinstance(node, ast.Call):
            func = node.func
            name = (func.id if isinstance(func, ast.Name) else
                    func.attr if isinstance(func, ast.Attribute) else "")
            if name not in ("import_module", "__import__"):
                continue
            if not node.args or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                add(node, "unresolved-dynamic-import")
                continue
            module = node.args[0].value
            if module.startswith("."):
                # A caller package may be supplied dynamically. Do not guess it.
                add(node, "unresolved-relative-dynamic-import")
                if len(node.args) < 2 or not isinstance(node.args[1], ast.Constant) or not isinstance(node.args[1].value, str):
                    continue
                try:
                    module = resolved(module, node.args[1].value)
                except (ImportError, ValueError):
                    continue
            module_ref(node, module, "literal-dynamic-import")
    return sorted(rows, key=lambda r: (r[0], r[1], r[2] or ""))


def scan_text(text, aliases):
    """Literal dotted and slash-path occurrences, including non-code references."""
    names = "|".join(map(re.escape, sorted(aliases)))
    pattern = re.compile(r"(?<![\w.])(?:" + re.escape(LEGACY + ".") + "|" +
                         re.escape(LEGACY_PATH) + r")(" + names + r")(?!\w)")
    return [(i, "literal-reference", name)
            for i, line in enumerate(text.splitlines(), 1)
            for name in sorted(set(pattern.findall(line)))]


def audit(root):
    root = Path(root).resolve()
    def git(*args):
        return bm.git(root, *args)
    if git("status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Tracked checkout must be clean")
    subject = git("rev-parse", "HEAD").decode().strip()
    paths = set(git("ls-files", "-z").decode().split("\0")[:-1])
    aliases = bm.RESEARCH_BRIDGES
    legacy = {p for p in paths if p.startswith(LEGACY_PATH) and p.endswith(".py")}
    canonical = {p for p in paths if p.startswith(CANONICAL_PATH) and p.endswith(".py")}
    legacy_only = sorted(p for p in legacy if CANONICAL_PATH + p[len(LEGACY_PATH):] not in canonical)
    alias_status = {}
    for name in sorted(aliases):
        p = LEGACY_PATH + name + ".py"
        canonical_p = CANONICAL_PATH + name + ".py"
        path = root / p
        if p not in paths or canonical_p not in paths or not path.is_file() or path.is_symlink():
            alias_status[name] = "missing-or-unsupported"
        elif not bm.research_bridge(p, path.read_bytes()):
            alias_status[name] = "unexpected-body"
        else:
            alias_status[name] = "cli" if b"_implementation.main()" in path.read_bytes() else "module"

    findings, errors, scanned_python, scanned_text = [], [], set(), set()
    dynamic_classifications = []
    for p in sorted(paths):
        path = root / p
        python = path.suffix == ".py"
        if not python and path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            if path.is_symlink() or any(parent.is_symlink() for parent in path.parents
                                        if parent != root and parent.is_relative_to(root)):
                raise ValueError("symlink")
            if path.stat().st_size > bm.MAX_FILE:
                raise ValueError("file-size-limit")
            if python:
                with tokenize.open(path) as f:
                    text = f.read()
            else:
                text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError, SyntaxError, ValueError) as exc:
            errors.append({"path": p, "phase": "read", "error": type(exc).__name__})
            continue
        scanned_text.add(p)
        rows = scan_text(text, aliases)
        if python:
            try:
                tree = ast.parse(text, filename=p)
                python_rows = scan_python(tree, p, aliases)
                rows += python_rows
                scanned_python.add(p)
                if any(kind in dynamic.SIGNALS for _, kind, _ in python_rows):
                    blob = git("rev-parse", subject + ":" + p).decode().strip()
                    dynamic_classifications.extend(dynamic.classify(tree, python_rows, p, blob, paths))
            except (SyntaxError, ValueError, RecursionError) as exc:
                errors.append({"path": p, "phase": "ast", "error": type(exc).__name__})
        for line, kind, alias in sorted(set(rows), key=lambda r: (r[0], r[1], r[2] or "")):
            findings.append({"path": p, "line": line, "kind": kind, "alias": alias,
                             "frozen": p in bm.FROZEN_PNP_PATHS})

    per_alias = {n: sorted({r["path"] for r in findings if r["alias"] == n
                           and r["path"] != LEGACY_PATH + n + ".py"})
                 for n in sorted(aliases)}
    legacy_findings = [r for r in findings if r["path"] in set(legacy_only)]
    python_paths = {p for p in paths if p.endswith(".py")}
    return {
        "schema": "remetheon.legacy-research-consumer-audit/1",
        "subject": subject,
        "scope": "Tracked Python AST and selected tracked text; not runtime certification",
        "release_disposition": "HOLD",
        "alias_retirement_authorized": False,
        "tracked_files": len(paths),
        "legacy_python_files": len(legacy),
        "canonical_python_files": len(canonical),
        "legacy_only_python_files": len(legacy_only),
        "legacy_only_paths": legacy_only,
        "legacy_only_ast_scanned": len(set(legacy_only) & scanned_python),
        "tracked_python_files": len(python_paths),
        "ast_scanned_files": len(scanned_python),
        "text_scanned_files": len(scanned_text),
        "python_scan_complete": python_paths == scanned_python,
        "unscanned_python_paths": sorted(python_paths - scanned_python),
        "errors": errors,
        "alias_status": alias_status,
        "alias_counts": dict(Counter(alias_status.values())),
        "alias_consumer_paths": per_alias,
        "aliases_with_no_observed_consumers": [n for n, p in per_alias.items() if not p],
        "legacy_only_consumer_paths": sorted({r["path"] for r in legacy_findings if r["alias"]}),
        "legacy_only_referenced_aliases": sorted({r["alias"] for r in legacy_findings if r["alias"]}),
        "legacy_only_findings": legacy_findings,
        "findings": findings,
        "dynamic_classification_schema": "remetheon.dynamic-source-candidates/1",
        "dynamic_classifications": dynamic_classifications,
        "dynamic_classification_counts": dict(Counter(r["status"] for r in dynamic_classifications)),
        "dynamic_reviewed_intent_counts": dict(Counter(r["reviewed_intent"] for r in dynamic_classifications)),
        "limitations": [
            "Text occurrences may be comments, documentation, or historical evidence, not executable consumers.",
            "Dynamic construction, re-exports, runtime dispatch, unscanned file formats and external callers are not exhaustively resolved.",
            "Dynamic classification is additive, source-bounded and not a runtime import guarantee.",
            "Zero observed consumers is not permission to remove an alias.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    report = audit(ROOT)
    args.report.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("subject", "legacy_only_python_files",
          "legacy_only_ast_scanned", "tracked_python_files", "ast_scanned_files",
          "text_scanned_files", "python_scan_complete", "alias_counts",
          "dynamic_classification_counts", "dynamic_reviewed_intent_counts",
          "release_disposition", "alias_retirement_authorized")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
