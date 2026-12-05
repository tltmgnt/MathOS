"""Precommitted benchmark trials and reproducible external-review handoffs.

Independent curators and reviewers must actually supply their own evidence.
A generated packet never asserts independence, novelty or peer acceptance.
"""
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile

from remetheon.memory.theorem_memory import _digest, _json
from mathos.research import theorem_benchmark as benchmark


def run_trial(corpus, digest, *, actions, timeout, wall_seconds, policies=None,
              lean=None, mathlib_root=None):
    """POSIX process-group wall limit for a whole benchmark trial.

    Fresh subprocess and temporary output; no claim of CPU/memory isolation.
    Timeout is a failed trial, never a negative theorem. Replay is separate.
    """
    if os.name != "posix":
        raise ValueError("POSIX process groups required")
    if (type(wall_seconds) not in (int, float) or not math.isfinite(wall_seconds)
            or wall_seconds <= 0):
        raise ValueError("positive finite wall budget required")
    if benchmark.validate_corpus(corpus) != digest:
        raise ValueError("corpus digest mismatch")
    benchmark._budget(actions, timeout)
    with tempfile.TemporaryDirectory(prefix="mathos-review-") as directory:
        source, output = Path(directory)/"corpus.json", Path(directory)/"package.json"
        source.write_text(_json(corpus), encoding="utf-8")
        cmd = [sys.executable, "-m", "mathos.research.theorem_benchmark_cli", "run",
               str(source), str(output), "--digest", digest, "--actions", str(actions),
               "--timeout", str(timeout)]
        if lean:
            cmd += ["--lean", str(lean)]
        if mathlib_root:
            cmd += ["--mathlib-root", str(mathlib_root)]
        for policy in policies or benchmark.POLICIES:
            if policy not in benchmark.SUPPORTED_POLICIES:
                raise ValueError("unknown benchmark policy")
            cmd += ["--policy", policy]
        with subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True) as process:
            try:
                _, stderr = process.communicate(timeout=wall_seconds)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.communicate()
                return {"status": "trial_timeout", "package": None}
            if process.returncode:
                return {"status": "trial_failed", "package": None,
                        "diagnostic": stderr[-4000:]}
        return {"status": "trial_completed", "package": json.loads(output.read_text())}


def review_packet(corpus, digest, package, *, revision, lean=None,
                  mathlib_root=None, timeout=60):
    """Replay proof content and prepare a reviewable, digest-bound packet."""
    if type(revision) is not str or not revision.strip():
        raise ValueError("source revision required")
    if not benchmark.verify_package(corpus, digest, package, lean=lean,
                                    mathlib_root=mathlib_root, timeout=timeout):
        raise ValueError("benchmark proof-content replay failed")
    body = {"version": "external-research-review/v1", "revision": revision,
            "corpus": corpus, "corpus_sha256": digest, "package": package,
            "summary": benchmark.summarize(package),
            "review": {"independent_curation": "not_established",
                       "semantic_fidelity": "not_reviewed",
                       "novelty": "not_reviewed",
                       "peer_acceptance": "not_established",
                       "required": ["independent corpus and frozen digest",
                                    "review exact formal statement mappings",
                                    "reproduce resolved proofs and negative controls",
                                    "measure time and resources independently",
                                    "assess literature novelty and significance"]}}
    return {"body": body, "digest": _digest(body)}


def verify_review_packet(packet, *, lean=None, mathlib_root=None, timeout=60):
    try:
        if set(packet) != {"body", "digest"} or _digest(packet["body"]) != packet["digest"]:
            return False
        b = packet["body"]
        return packet == review_packet(b["corpus"], b["corpus_sha256"], b["package"],
                                       revision=b["revision"], lean=lean,
                                       mathlib_root=mathlib_root, timeout=timeout)
    except (ValueError, KeyError, TypeError, AttributeError):
        return False
