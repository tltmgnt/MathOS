"""Audit a frozen external benchmark inventory against a mapped UMIR corpus.

The independent curator supplies the inventory from the exact dataset revision.
Completeness of IDs is not semantic equivalence or proof of independence.
"""
from remetheon.memory.theorem_memory import _digest
from mathos.research.theorem_benchmark import validate_corpus


def audit(manifest, corpus):
    if (type(manifest) is not dict or set(manifest) != {
            "version", "dataset", "revision", "url", "test_symbols"}
            or manifest["version"] != "external-benchmark-inventory/v1"
            or any(type(manifest[k]) is not str or not manifest[k].strip()
                   for k in ("dataset", "revision", "url"))
            or type(manifest["test_symbols"]) is not list
            or not manifest["test_symbols"]
            or any(type(s) is not str or not s.strip() for s in manifest["test_symbols"])
            or len(set(manifest["test_symbols"])) != len(manifest["test_symbols"])):
        raise ValueError("invalid frozen benchmark inventory")
    digest = validate_corpus(corpus)
    wanted = set(manifest["test_symbols"])
    mapped = set()
    duplicates = set()
    other = []
    for case in corpus["cases"]:
        if case["split"] != "test":
            continue
        source = case["source"]
        if (source["revision"] != manifest["revision"] or source["url"] != manifest["url"]
                or source["mapping"] not in ("translation", "external")):
            other.append(case["id"])
            continue
        symbol = source["symbol"]
        if symbol in mapped:
            duplicates.add(symbol)
        mapped.add(symbol)
    missing, unexpected = sorted(wanted - mapped), sorted(mapped - wanted)
    return {"version": "benchmark-coverage-audit/v1", "dataset": manifest["dataset"],
            "manifest_sha256": _digest(manifest), "corpus_sha256": digest,
            "inventory_cases": len(wanted), "mapped_cases": len(wanted & mapped),
            "missing": missing, "unexpected": unexpected, "duplicates": sorted(duplicates),
            "other_test_cases": sorted(other),
            "exact_inventory_coverage": not (missing or unexpected or duplicates or other),
            "semantic_fidelity": "not_reviewed",
            "independent_curation": "not_established"}
