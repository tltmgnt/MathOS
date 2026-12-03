"""ATGA-R multi-model advisory; no model output authorizes a repair.

Offline provider fixtures are replayable; live normalized suggestions are
observations, not authenticated provider provenance or independent review.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from remetheon.research import atga_execute as ex
from remetheon.research import atga_repair as planner
from remetheon.research import interface_gaps as gaps

PINS = {"toporepair.py": planner.TRU_BLOB,
        "collaboration.py": "7deaf1eb302f164b5d9924d8b81feb4aa724af05",
        "adapters.py": "7b292878155bb588469005295250d4b6d7f0ca75"}
ACTIONS = ("resolve-dependencies", "review-api-contract", "review-security",
           "verify-evidence", "reproduce-regression", "review-manually")
PROVIDERS = ("openai", "anthropic", "google", "xai", "meta", "deepseek",
             "mistral", "qwen", "huggingface", "local")
KEYS = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY",
        "google": "GEMINI_API_KEY", "xai": "XAI_API_KEY", "deepseek": "DEEPSEEK_API_KEY",
        "mistral": "MISTRAL_API_KEY", "qwen": "DASHSCOPE_INTL_API_KEY",
        "huggingface": "HF_TOKEN"}
DIAGNOSTICS = dict(zip(ACTIONS, ("Requires-Python", "API contract", "security policy",
                                 "hash mismatch", "test failed", "")))
MAX_LIVE = 4


def modules(checkout):
    planner.pinned_source(checkout)
    root = Path(checkout).resolve(strict=True)
    result = {}
    for name, pin in PINS.items():
        data = ex.read_source(root, name)
        if planner.blob_id(data) != pin:
            raise ValueError("Advisory module pin mismatch")
        result[name] = data
    return result


def context(checkout, target, gate, category):
    """Bind advice to a fresh baseline plan and actionable gate.

    Only a fixed diagnostic category, not raw logs, is used.
    """
    if category not in ACTIONS or gate not in gaps.GATES:
        raise ValueError("Unknown gate or diagnostic category")
    planning = planner.plan(checkout, target)
    if gate not in {t["gate"] for t in planning["body"]["tasks"] if t["status"] == "review-required"}:
        raise ValueError("Gate not on baseline frontier")
    incident = {"graph": {k: sorted(v) for k, v in gaps.PREREQUISITES.items()},
                "changed": [gate], "diagnostic": DIAGNOSTICS[category]}
    return {"schema": "mathos.atga-advisory-context/1", "target": target, "gate": gate,
            "category": category, "planning_digest": planning["digest"],
            "incident_sha256": ex.fingerprint(incident), "incident": incident}


def provider_list(providers, limit=len(PROVIDERS)):
    if (type(providers) is not list or not 2 <= len(providers) <= limit
            or any(type(p) is not str or p not in PROVIDERS for p in providers)
            or len(set(providers)) != len(providers)):
        raise ValueError("Distinct supported provider profiles required")


def invoke(mods, script, args, *, credential=None, fixture=None):
    """Only reviewed modules run; child inherits no unrelated credentials."""
    with tempfile.TemporaryDirectory(prefix="atga-advice-") as tmp:
        root = Path(tmp)
        ex.stage(root / "runner", mods)
        home = root / "home"
        home.mkdir()
        env = {"PATH": os.defpath, "HOME": str(home), "TMPDIR": str(home)}
        if credential:
            env[credential[0]] = credential[1]
        if fixture is not None:
            raw = planner.canonical(fixture).encode()
            if len(raw) > ex.MAX_FILE:
                raise ValueError("Panel request too large")
            path = root / "request.json"
            path.write_bytes(raw)
            args = [str(path), *args]
        cmd = [sys.executable, "-I", "-B", "-c", ex.LAUNCH,
               str(root / "runner" / script), *args]
        result = subprocess.run(cmd, cwd=root, env=env, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=45)
        if result.returncode or len(result.stdout) > ex.MAX_FILE:
            raise ValueError("Advisory process rejected")
        return json.loads(result.stdout)


def summarize(votes, category):
    counts = Counter(v["action"] for v in votes.values() if v["status"] == "accepted")
    complete = sum(counts.values()) == len(votes)
    consensus = next(iter(counts)) if complete and len(counts) == 1 else None
    return {"counts": {a: counts[a] for a in ACTIONS}, "consensus": consensus,
            "deterministic_action": category,
            "status": ("incomplete-review-required" if not complete else
                       "aligned-review-required" if consensus == category else
                       "disagreement-review-required")}


def envelope(ctx, votes, mode, request_digest):
    body = {"schema": "mathos.atga-advisory/1", "mode": mode, "context": ctx,
            "tru_commit": planner.TRU_COMMIT, "module_pins": PINS,
            "request_sha256": request_digest, "votes": votes,
            **summarize(votes, ctx["category"]),
            "required_validation": ["regression", "security", "independent-review"],
            "fresh_validation_required": True, "verified_gate_count": 0,
            "release_disposition": "HOLD", "execution_authorized": False,
            "scope": "Action advice only; no patch, provider authentication or gate acceptance"}
    return {"body": body, "digest": ex.fingerprint(body)}


def offline(checkout, ctx, providers, submissions):
    fresh = context(checkout, ctx["target"], ctx["gate"], ctx["category"])
    if planner.canonical(ctx) != planner.canonical(fresh):
        raise ValueError("Stale advisory context")
    provider_list(providers)
    if type(submissions) is not dict or not set(submissions) <= set(providers):
        raise ValueError("Unexpected submission")
    request = {"incident": fresh["incident"], "providers": providers, "submissions": {}}
    for provider, row in submissions.items():
        # Bind externally collected response to both the plan and incident.
        if (type(row) is not dict or set(row) != {"context_sha256", "response"}
                or row["context_sha256"] != ex.fingerprint(fresh)):
            request["submissions"][provider] = {"incident_sha256": "", "response": None}
        else:
            request["submissions"][provider] = {"incident_sha256": fresh["incident_sha256"],
                                                 "response": row["response"]}
    packet = invoke(modules(checkout), "collaboration.py", [], fixture=request)
    r = packet["report"]
    if (ex.fingerprint(r) != packet["sha256"] or r["request_sha256"] != ex.fingerprint(request)
            or r["incident_sha256"] != fresh["incident_sha256"]
            or r["execution_authorized"] is not False or r["fresh_validation_required"] is not True
            or set(r["votes"]) != set(providers)):
        raise ValueError("Panel evidence scope mismatch")
    votes = r["votes"]
    for vote in votes.values():
        if vote["status"] == "accepted":
            if vote["action"] not in ACTIONS or not ex.valid_sha(vote["response_sha256"]):
                raise ValueError("Invalid accepted vote")
        elif vote["status"] not in ("missing", "rejected"):
            raise ValueError("Invalid vote status")
    summary = summarize(votes, fresh["category"])
    if any(r[k] != v for k, v in summary.items()):
        raise ValueError("Independent aggregation mismatch")
    return envelope(fresh, votes, "offline-replayable", ex.fingerprint(
        {"context": ctx, "providers": providers, "submissions": submissions}))


def verify(checkout, ctx, providers, submissions, packet):
    return planner.canonical(offline(checkout, ctx, providers, submissions)) == planner.canonical(packet)


def model_allowed(provider, model):
    if type(model) is not str or len(model) > 192:
        return False
    if provider == "huggingface":
        return re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*:(together|novita|deepinfra)", model) is not None
    if provider == "local":
        return re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}(?::[A-Za-z0-9][A-Za-z0-9_.-]{0,63})?", model) is not None
    return re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", model) is not None


def live(checkout, ctx, models, approved, *, allow_live=False, allow_local=False):
    """At most one request per configured provider, maximum four, no retries."""
    fresh = context(checkout, ctx["target"], ctx["gate"], ctx["category"])
    if planner.canonical(ctx) != planner.canonical(fresh):
        raise ValueError("Stale advisory context")
    if type(models) is not dict:
        raise ValueError("Explicit provider/model map required")
    provider_list(list(models), MAX_LIVE)
    request = {"context": ctx, "models": models}
    if not ex.valid_sha(approved) or ex.fingerprint(request) != approved:
        raise ValueError("Exact advisory approval required")
    creds = {}
    for provider, model in models.items():
        if not model_allowed(provider, model):
            raise ValueError("Invalid model ID")
        if provider == "local":
            if allow_local is not True:
                raise ValueError("Explicit local daemon consent required")
        else:
            if provider not in KEYS or allow_live is not True:
                raise ValueError("Unsupported provider or missing live consent")
            key = os.environ.get(KEYS[provider])
            if not key or not re.fullmatch(r"[!-~]{1,4096}", key):
                raise ValueError("Missing or invalid provider credential")
            creds[provider] = (KEYS[provider], key)
    mods = modules(checkout)
    votes = {}
    for provider, model in sorted(models.items()):
        try:
            packet = invoke(mods, "adapters.py",
                            [provider, model, ctx["category"],
                             "--allow-local" if provider == "local" else "--allow-live"],
                            credential=creds.get(provider))
            r = packet["report"]
            if (ex.fingerprint(r) != packet["sha256"] or r["provider"] != provider
                    or r["model"] != model or r["diagnostic_category"] != ctx["category"]
                    or r["suggestion"] not in ACTIONS or r["execution_authorized"] is not False
                    or r["status"] != "advisory-review-required"):
                raise ValueError("Wrong advisory response")
            votes[provider] = {"status": "accepted", "action": r["suggestion"],
                               "model": model, "observation_sha256": packet["sha256"]}
        except (ValueError, OSError, TypeError, KeyError, subprocess.SubprocessError):
            votes[provider] = {"status": "rejected", "model": model, "reason": "provider-or-contract-failure"}
    return envelope(fresh, votes, "live-observations-not-replayable", approved)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout", type=Path)
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("context")
    c.add_argument("--target", choices=sorted(gaps.TARGETS), default="unified")
    c.add_argument("--gate", required=True, choices=sorted(gaps.GATES))
    c.add_argument("--category", required=True, choices=ACTIONS)
    o = sub.add_parser("offline")
    o.add_argument("request", type=Path)
    o.add_argument("--verify", type=Path)
    l = sub.add_parser("live")
    l.add_argument("request", type=Path)
    l.add_argument("--approve-sha256", required=True)
    l.add_argument("--allow-live", action="store_true")
    l.add_argument("--allow-local", action="store_true")
    args = p.parse_args()
    try:
        if args.command == "context":
            result = context(args.checkout, args.target, args.gate, args.category)
        else:
            request = ex.read_json(args.request)
            if args.command == "offline":
                if set(request) != {"context", "providers", "submissions"}:
                    raise ValueError("Invalid offline request")
                result = offline(args.checkout, **{"ctx": request["context"],
                                 "providers": request["providers"], "submissions": request["submissions"]})
                if args.verify and planner.canonical(result) != planner.canonical(ex.read_json(args.verify)):
                    raise ValueError("Advisory replay mismatch")
            else:
                if set(request) != {"context", "models"}:
                    raise ValueError("Invalid live request")
                result = live(args.checkout, request["context"], request["models"], args.approve_sha256,
                              allow_live=args.allow_live, allow_local=args.allow_local)
        print(json.dumps(result, indent=2, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError, RecursionError):
        p.exit(1, "Advisory rejected; no execution authorized\n")


if __name__ == "__main__":
    main()
