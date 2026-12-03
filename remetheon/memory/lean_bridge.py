"""Replay only trusted repository-registered Lean claims; never execute stored code."""
import hashlib
from mathos.research import lean_first

KIND = "lean-registered/v1"


def _evidence(claim_id):
    if type(claim_id) is not str or not lean_first.ID_RE.fullmatch(claim_id):
        raise ValueError("invalid claim identifier")
    root = lean_first.ROOT
    manifest = lean_first.DEFAULT_REGISTRY
    original_manifest = manifest.read_bytes()
    claims = lean_first._registry(manifest)
    claim = next((c for c in claims if c["claim_id"] == claim_id), None)
    if claim is None:
        raise ValueError("claim not in trusted registry")
    path, original = lean_first._source(root, claim["source"])
    lean, version = lean_first._lean_executable(None)
    result = lean_first._replay(lean, root, claim, original)
    if manifest.read_bytes() != original_manifest or path.read_bytes() != original:
        raise RuntimeError("trusted source changed during replay")
    statement = {"claim_id": claim_id, "theorem": claim["theorem"],
                 "expected_type": claim["expected_type"], "source": claim["source"],
                 "source_sha256": hashlib.sha256(original).hexdigest(),
                 "registry_sha256": hashlib.sha256(original_manifest).hexdigest(),
                 "lean_version": lean_first.LEAN_VERSION}
    cert = {"formal_result": result, "toolchain": version}
    return statement, cert


def verify_registered(claim, certificate):
    try:
        if type(claim) is not dict or type(certificate) is not dict:
            return False
        expected, evidence = _evidence(claim["claim_id"])
        return (claim == expected and certificate == evidence and
                evidence["formal_result"]["status"] == "KERNEL_CHECKED_SCOPE_ONLY")
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, UnicodeError):
        return False


def remember_registered(knowledge, claim_id, *, dependencies=()):
    """Replay and admit a named exact formal proposition, not an informal claim."""
    from remetheon.memory.registry import encode
    claim, cert = _evidence(claim_id)
    return knowledge.admit(encode(KIND, claim), cert, dependencies=dependencies)
