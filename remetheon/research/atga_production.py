"""Consolidated ATGA-R readiness assessment, never a deployment authorization.

Trust policy and its expected digest are independently retained external inputs.
Ed25519 authenticates statements, not reviewer identity, independence or truth.
This verifier must run from a separately reviewed trusted checkout.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import tempfile

from remetheon.research import atga_acceptance as ac
from remetheon.research import atga_execute as ex
from remetheon.research import atga_release as rel
from remetheon.research import atga_repair as planner

DOMAIN = b"mathos.atga-production-review/1\0"
ROLES = tuple(sorted(rel.EXTERNAL))
REQUIREMENTS = {**{k: (k,) for k in ROLES},
                **{"interface:" + k: ("native_acceptance", "security_review") for k in ac.CRITERIA}}
MAX_ARTIFACTS = 64
MAX_BYTES = 8 * 1024 * 1024
MAX_VALIDITY_SECONDS = 30 * 24 * 3600
OPENSSL = "/usr/bin/openssl"
# RFC 8410 SubjectPublicKeyInfo for a raw Ed25519 32-byte public key.
SPKI_PREFIX = bytes.fromhex("302a300506032b6570032100")


def timestamp(value):
    if type(value) is not str or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", value):
        raise ValueError("Expected UTC timestamp")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def validate_policy(policy, expected, now):
    fields = {"schema", "reviewers", "revoked", "issued_at", "expires_at"}
    if (type(policy) is not dict or set(policy) != fields
            or policy["schema"] != "mathos.atga-public-trust/1"
            or not ex.valid_sha(expected) or ex.fingerprint(policy) != expected):
        raise ValueError("Independent trust policy digest mismatch")
    issued, expires = timestamp(policy["issued_at"]), timestamp(policy["expires_at"])
    if not issued <= now < expires or not 0 < (expires-issued).total_seconds() <= MAX_VALIDITY_SECONDS:
        raise ValueError("Trust policy expired or not yet valid")
    revoked = policy["revoked"]
    if (type(revoked) is not list or len(revoked) > 1000
            or any(not ex.valid_sha(v) for v in revoked) or len(set(revoked)) != len(revoked)):
        raise ValueError("Invalid revocation list")
    reviewers = policy["reviewers"]
    if type(reviewers) is not dict or set(reviewers) != set(ROLES):
        raise ValueError("Incomplete role policy")
    for row in reviewers.values():
        if (type(row) is not dict or set(row) != {"id", "public_key"}
                or type(row["id"]) is not str or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", row["id"])
                or not ex.valid_sha(row["public_key"]) or row["public_key"] == "0" * 64):
            raise ValueError("Invalid reviewer public key")
    if (len({r["id"] for r in reviewers.values()}) != len(ROLES)
            or len({r["public_key"] for r in reviewers.values()}) != len(ROLES)):
        raise ValueError("Distinct role identities and keys required")
    return reviewers


def message(statement, role, identity):
    return DOMAIN + planner.canonical({"role": role, "reviewer": identity,
                                       "statement": statement}).encode("utf-8")


def signature_valid(public_key, signature, payload):
    if not ex.valid_sha(public_key) or type(signature) is not str or not re.fullmatch(r"[0-9a-f]{128}", signature):
        return False
    # Fixed executable, argument vector and temporary files; no shell or signing keys.
    with tempfile.TemporaryDirectory(prefix="atga-ed25519-") as tmp:
        root = Path(tmp)
        key, sig, data = (root / n for n in ("key.der", "signature", "message"))
        key.write_bytes(SPKI_PREFIX + bytes.fromhex(public_key))
        sig.write_bytes(bytes.fromhex(signature))
        data.write_bytes(payload)
        result = subprocess.run([OPENSSL, "pkeyutl", "-verify", "-pubin", "-keyform", "DER",
                                 "-inkey", str(key), "-rawin", "-in", str(data), "-sigfile", str(sig)],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=10, env={"PATH": "/usr/bin:/bin"})
        return result.returncode == 0


def verify_receipts(receipts, policy, policy_digest, subject, audit_digest, artifact_root, now):
    reviewers = validate_policy(policy, policy_digest, now)
    if type(receipts) is not list or len(receipts) > len(REQUIREMENTS):
        raise ValueError("Invalid receipt collection")
    root = Path(artifact_root).resolve(strict=True)
    accepted, rejected, seen = {}, {}, set()
    cache = {}
    total = 0
    for receipt in receipts:
        if type(receipt) is not dict or set(receipt) != {"statement", "signatures"}:
            raise ValueError("Invalid receipt envelope")
        s = receipt["statement"]
        fields = {"schema", "requirement", "subject", "audit_digest", "policy_digest",
                  "decision", "issued_at", "expires_at", "criteria", "artifacts"}
        if type(s) is not dict or set(s) != fields or s["schema"] != "mathos.atga-production-review/1":
            raise ValueError("Invalid release statement")
        name = s["requirement"]
        if type(name) is not str or name not in REQUIREMENTS or name in seen:
            raise ValueError("Unknown or duplicate requirement")
        seen.add(name)
        identity = ex.fingerprint(s)
        if identity in policy["revoked"]:
            rejected[name] = "revoked"
            continue
        if (s["subject"] != subject or s["audit_digest"] != audit_digest or s["policy_digest"] != policy_digest
                or s["decision"] != "accept"):
            rejected[name] = "scope-or-decision-mismatch"
            continue
        issued, expires = timestamp(s["issued_at"]), timestamp(s["expires_at"])
        if (not timestamp(policy["issued_at"]) <= issued <= now < expires <= timestamp(policy["expires_at"])
                or not 0 < (expires-issued).total_seconds() <= MAX_VALIDITY_SECONDS):
            rejected[name] = "expired-or-not-yet-valid"
            continue
        artifacts, criteria = s["artifacts"], s["criteria"]
        expected = set(ac.CRITERIA[name.split(":", 1)[1]]) if name.startswith("interface:") else {name}
        if (type(artifacts) is not dict or not 1 <= len(artifacts) <= MAX_ARTIFACTS
                or any(not ex.valid_path(k) or not ex.valid_sha(v) for k, v in artifacts.items())
                or type(criteria) is not dict or set(criteria) != expected
                or any(type(paths) is not list or not paths or
                       any(type(p) is not str or p not in artifacts for p in paths) or
                       len(set(paths)) != len(paths) for paths in criteria.values())
                or set(artifacts) != {p for paths in criteria.values() for p in paths}):
            raise ValueError("Incomplete criterion evidence")
        sigs = receipt["signatures"]
        if type(sigs) is not dict or set(sigs) != set(REQUIREMENTS[name]):
            rejected[name] = "missing-role-signature"
            continue
        if not all(signature_valid(reviewers[role]["public_key"], sigs[role],
                                   message(s, role, reviewers[role]["id"])) for role in REQUIREMENTS[name]):
            rejected[name] = "invalid-signature"
            continue
        valid = True
        for path, digest in artifacts.items():
            if path not in cache:
                if len(cache) >= MAX_ARTIFACTS:
                    raise ValueError("Aggregate artifact count exceeded")
                data = ex.read_source(root, path)
                total += len(data)
                if total > MAX_BYTES:
                    raise ValueError("Aggregate artifact bytes exceeded")
                cache[path] = (ex.sha(data), bool(data))
            if cache[path] != (digest, True):
                valid = False
        if not valid:
            rejected[name] = "artifact-mismatch"
            continue
        accepted[name] = identity
    # Re-read accepted artifacts to detect changes within the verification pass.
    for path, (digest, nonempty) in cache.items():
        data = ex.read_source(root, path)
        if (ex.sha(data), bool(data)) != (digest, nonempty):
            raise ValueError("Evidence changed during assessment")
    return accepted, rejected


def assess(source, *, benchmark=None, benchmark_digest=None, browser=None,
           browser_digest=None, runs=None, allow_live=False, policy=None,
           policy_digest=None, receipts=None, artifacts=None):
    current = ac.subject(source)
    audit = rel.audit(source, benchmark, benchmark_digest, runs, allow_live=allow_live,
                      browser_report=browser, expected_browser_digest=browser_digest)
    if audit["body"]["subject"] != current:
        raise ValueError("Engineering subject changed")
    now = utc_now()
    accepted, rejected = {}, {}
    if policy is not None:
        if artifacts is None:
            raise ValueError("External artifact directory required")
        if Path(artifacts).resolve(strict=True).is_relative_to(Path(source).resolve(strict=True)):
            raise ValueError("Evidence must be outside subject checkout")
        accepted, rejected = verify_receipts(receipts if receipts is not None else [],
                                             policy, policy_digest, current, audit["digest"], artifacts, now)
    elif receipts is not None or policy_digest is not None or artifacts is not None:
        raise ValueError("External trust policy required")
    # Apply the authored topology rather than treating signed descendants as closed.
    closed = set()
    while True:
        ready = {k for k in ac.CRITERIA if "interface:" + k in accepted
                 and set(ac.gaps.PREREQUISITES[k]) <= closed}
        if ready <= closed:
            break
        closed.update(ready)
    engineering_open = audit["body"]["engineering_open"]
    external_open = sorted(set(ROLES) - set(accepted))
    interface_open = sorted(set(ac.CRITERIA) - closed)
    ready = not (engineering_open or external_open or interface_open)
    if ac.subject(source) != current:
        raise ValueError("Release subject changed during assessment")
    body = {"schema": "mathos.atga-production-assessment/1", "subject": current,
            "assessed_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "trust_policy_digest": policy_digest,
            "audit": audit, "signed_requirements": accepted, "rejected_requirements": rejected,
            "engineering_open": engineering_open, "external_open": external_open,
            "interface_open": interface_open, "interface_review_accepted": sorted(closed),
            "status": "eligible-for-final-human-decision" if ready else "blocked",
            "release_disposition": "HOLD", "execution_authorized": False,
            "publication_authorized": False, "deployment_authorized": False,
            "scope": "Signed review statements and engineering metadata; no self-certification or deployment"}
    return {"body": body, "digest": ex.fingerprint(body)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    for name in ("benchmark", "browser", "runs", "policy", "receipts", "artifacts"):
        p.add_argument("--" + name, type=Path)
    for name in ("benchmark", "browser", "policy"):
        p.add_argument("--" + name + "-sha256")
    p.add_argument("--allow-live-public-ci", action="store_true")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    try:
        root = args.source.resolve(strict=True)
        paths = [args.benchmark, args.browser, args.runs, args.policy, args.receipts, args.artifacts, args.output]
        if any(path.resolve().is_relative_to(root) for path in paths if path is not None):
            raise ValueError("External evidence and output must be outside source")
        def load(path):
            return ex.read_json(path) if path is not None else None
        result = assess(root, benchmark=load(args.benchmark), benchmark_digest=args.benchmark_sha256,
                        browser=load(args.browser), browser_digest=args.browser_sha256, runs=load(args.runs),
                        allow_live=args.allow_live_public_ci, policy=load(args.policy), policy_digest=args.policy_sha256,
                        receipts=load(args.receipts), artifacts=args.artifacts)
        with args.output.open("x", encoding="utf-8") as out:
            json.dump(result, out, indent=2, sort_keys=True)
            out.write("\n")
        print("Release HOLD: " + result["body"]["status"])
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
        p.exit(1, "Production assessment rejected; no authorization\n")


if __name__ == "__main__":
    raise SystemExit(main())
