"""Repeated, frozen-corpus benchmark trials with fresh proof replay.

Wall limits are applied per trial by research_review. Timing and execution
observations are not kernel-certified; CPU/RAM/GPU/network limits must be
supplied externally. This protocol is not an independent curator or reviewer.
"""
import math
import statistics

from mathos.memory.theorem_memory import _digest
from mathos.research import research_review, theorem_benchmark as bench


def _config(corpus, digest, policies, actions, timeout, wall_seconds, repetitions):
    if bench.validate_corpus(corpus) != digest:
        raise ValueError("corpus differs from frozen digest")
    bench._budget(actions, timeout)
    if (type(policies) is not list or not policies or len(set(policies)) != len(policies)
            or any(p not in bench.SUPPORTED_POLICIES for p in policies)):
        raise ValueError("invalid policy selection")
    if (type(wall_seconds) not in (int, float) or not math.isfinite(wall_seconds)
            or wall_seconds <= 0 or type(repetitions) is not int or repetitions < 2):
        raise ValueError("positive wall limit and at least two repetitions required")
    return {"policies": policies, "actions": actions, "timeout": timeout,
            "wall_seconds": wall_seconds, "repetitions": repetitions}


def _summary(corpus, config, trials):
    """Include timed-out/failed runs in the denominator; never cherry-pick."""
    expected = sum(c["split"] == "test" for c in corpus["cases"])
    summary = {}
    for policy in config["policies"]:
        rows = [t for t in trials if t["policy"] == policy]
        matched, wrong, unresolved, incomplete, complete_counts = 0, 0, 0, 0, []
        for trial in rows:
            package = trial["package"]
            if package is None:
                incomplete += expected
                continue
            counts = bench.summarize(package)[policy]
            matched += counts.get("matched", 0)
            wrong += counts.get("contradicted_label", 0)
            unresolved += counts.get("unresolved", 0)
            complete_counts.append(counts.get("matched", 0))
        summary[policy] = {
            "test_case_trials": expected * config["repetitions"],
            "matched": matched, "contradicted_label": wrong,
            "unresolved": unresolved, "incomplete_trial_cases": incomplete,
            "completed_trials": len(complete_counts),
            "median_matched_completed_trials": (statistics.median(complete_counts)
                                                 if complete_counts else None),
        }
    return summary


def run(corpus, digest, *, policies, actions, timeout, wall_seconds, repetitions,
        revision, lean=None, mathlib_root=None):
    """Separate fresh subprocess per policy/repetition; rotate policy order."""
    config = _config(corpus, digest, policies, actions, timeout, wall_seconds, repetitions)
    if type(revision) is not str or not revision.strip():
        raise ValueError("source revision required")
    trials = []
    for i in range(repetitions):
        offset = i % len(policies)
        for policy in policies[offset:] + policies[:offset]:
            result = research_review.run_trial(corpus, digest, actions=actions,
                timeout=timeout, wall_seconds=wall_seconds, policies=[policy],
                lean=lean, mathlib_root=mathlib_root)
            package = result["package"]
            if package is not None and not bench.verify_package(
                    corpus, digest, package, lean=lean, mathlib_root=mathlib_root,
                    timeout=timeout):
                raise ValueError("trial proof package failed independent replay")
            trials.append({"repetition": i, "policy": policy,
                           "status": result["status"], "package": package})
    body = {"version": "competitive-trials/v1", "corpus_sha256": digest,
            "revision": revision, "configuration": config, "trials": trials,
            "summary": _summary(corpus, config, trials),
            "resource_isolation": "external_controls_not_verified",
            "independent_review": "not_established"}
    packet = {"body": body, "digest": _digest(body)}
    if not verify(corpus, digest, packet, lean=lean, mathlib_root=mathlib_root,
                  timeout=timeout):
        raise ValueError("trial report failed replay")
    return packet


def verify(corpus, digest, packet, *, lean=None, mathlib_root=None, timeout=60):
    """Verify completeness and proof content, not observed timing or execution."""
    try:
        if set(packet) != {"body", "digest"} or _digest(packet["body"]) != packet["digest"]:
            return False
        b = packet["body"]
        if (set(b) != {"version", "corpus_sha256", "revision", "configuration",
                       "trials", "summary", "resource_isolation", "independent_review"}
                or b["version"] != "competitive-trials/v1"
                or b["corpus_sha256"] != digest or type(b["revision"]) is not str
                or not b["revision"].strip()
                or b["resource_isolation"] != "external_controls_not_verified"
                or b["independent_review"] != "not_established"):
            return False
        config = _config(corpus, digest, **b["configuration"])
        expected = {(i, p) for i in range(config["repetitions"]) for p in config["policies"]}
        seen = set()
        if type(b["trials"]) is not list:
            return False
        for t in b["trials"]:
            if set(t) != {"repetition", "policy", "status", "package"}:
                return False
            key = (t["repetition"], t["policy"])
            if type(t["repetition"]) is not int or key not in expected or key in seen:
                return False
            seen.add(key)
            package = t["package"]
            if t["status"] == "trial_completed":
                if (package is None or not bench.verify_package(corpus, digest, package,
                        lean=lean, mathlib_root=mathlib_root, timeout=timeout)):
                    return False
                c = package["configuration"]
                if (c["actions"] != config["actions"] or c["timeout"] != config["timeout"]
                        or c["policies"] != [t["policy"]]):
                    return False
            elif t["status"] not in ("trial_timeout", "trial_failed") or package is not None:
                return False
        return seen == expected and b["summary"] == _summary(corpus, config, b["trials"])
    except (ValueError, TypeError, KeyError, AttributeError, ArithmeticError):
        return False
