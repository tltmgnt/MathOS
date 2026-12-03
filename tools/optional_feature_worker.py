"""Finite optional-feature checks executed only in a disposable installed probe."""
import argparse
from copy import deepcopy
from fractions import Fraction
import hashlib
import importlib
import importlib.metadata
import importlib.util
from io import BytesIO
from itertools import product
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import sysconfig
import traceback
from unittest.mock import patch

OLD = "math" + "os"
ROOTS = ("remetheon", OLD, "remetheonx")
TESSERACT = "/usr/bin/tesseract"
OCR_COMMAND = [TESSERACT, "stdin", "stdout", "-l", "eng", "--psm", "7"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rejected(call, error, contains=None):
    try:
        call()
    except error as exc:
        require(contains is None or contains in str(exc), "unexpected failure reason")
        return True
    raise ValueError("negative control accepted")


def baseline():
    from remetheon.ai_engine import AIEngine
    from remetheon.workspace_ocr import recognize
    from remetheon.research.pnp_external_satlib import glucose
    linear = importlib.import_module(OLD + ".research.external_linear_certificates")
    names = ("PIL", "openai", "pysat", "z3", "numpy", "scipy", "playwright", "models", "scripts")
    require(all(importlib.util.find_spec(n) is None for n in names), "dependency leakage")
    require("OPENAI_API_KEY" not in os.environ, "unexpected key")
    rejected(lambda: AIEngine().solve("2+2"), RuntimeError, "not configured")
    with patch.dict(os.environ, {"OPENAI_API_KEY": "synthetic-offline-key"}):
        rejected(lambda: AIEngine().solve("2+2"), RuntimeError, "Install the openai package")
    rejected(lambda: recognize(b"fixture", "image/png"), RuntimeError, "dependencies unavailable")
    rejected(lambda: glucose(1, [[1]]), ModuleNotFoundError)
    system = linear.problem(1, [{"a": ["1"], "b": "1"}])
    require(linear.z3_candidate(system, timeout_ms=1000) ==
            {"status": "unavailable", "decision": "unknown", "reason": "z3_missing"},
            "missing Z3 behavior")
    return {"absent_imports": list(names), "negative_controls": 5,
            "remote_requests": 0}


def ai():
    import openai
    import httpx
    from remetheon.ai_engine import AIEngine
    requests = []
    def exercise(answer):
        def handler(request):
            require(request.method == "POST" and request.url.host == "sdk-test.invalid"
                    and request.url.path == "/v1/responses", "unexpected SDK request")
            require(request.headers["authorization"] == "Bearer synthetic-offline-key",
                    "unexpected auth")
            data = json.loads(request.content)
            require(data["model"] == "offline-test-model" and "2+2" in data["input"],
                    "request content")
            requests.append(data)
            return httpx.Response(200, json={
                "id": "resp_offline", "object": "response", "created_at": 0,
                "status": "completed", "model": "offline-test-model",
                "output": [{"id": "msg_offline", "type": "message", "role": "assistant",
                            "status": "completed", "content": [{"type": "output_text",
                                "text": answer, "annotations": []}]}],
                "parallel_tool_calls": False, "tool_choice": "none",
                "tools": [], "temperature": 1.0, "top_p": 1.0})
        # Isolate host-discovery metadata, not SDK request/response handling.
        with patch("openai._base_client.get_platform", return_value="Linux"), \
                openai.OpenAI(api_key="synthetic-offline-key", base_url="https://sdk-test.invalid/v1",
                             max_retries=0, http_client=httpx.Client(
                                 transport=httpx.MockTransport(handler), trust_env=False)) as client:
            with patch.dict(os.environ, {"OPENAI_API_KEY": "synthetic-offline-key"}):
                with patch("openai.OpenAI", return_value=client):
                    return AIEngine(model="offline-test-model").solve("2+2")
    result = exercise("  Synthetic reasoning.  ")
    require(result["answer"] == "Synthetic reasoning."
            and result["verification_status"] == "unverified", "AI assurance boundary")
    rejected(lambda: exercise(" "), RuntimeError, "empty response")
    require(len(requests) == 2, "mock transport coverage")
    require("OPENAI_API_KEY" not in os.environ, "key retained")
    return {"mock_transport_requests": requests, "result": result,
            "empty_response_rejected": True, "remote_requests": 0,
            "sdk_host_platform_metadata": "synthetic Linux fixture"}


def ocr():
    from PIL import Image, ImageDraw, ImageFont
    from PIL.PngImagePlugin import PngInfo
    from remetheon import workspace_ocr
    require(workspace_ocr.TESSERACT == TESSERACT, "OCR executable changed")
    font_path = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    image = Image.new("RGB", (640, 180), "white")
    ImageDraw.Draw(image).text((50, 30), "12345", fill="black",
                              font=ImageFont.truetype(str(font_path), 84))
    fixture = BytesIO()
    info = PngInfo()
    info.add_text("synthetic_metadata", "discard")
    image.save(fixture, format="PNG", pnginfo=info)
    real_run = subprocess.run
    captured = []
    def checked_run(args, **kwargs):
        require(args == OCR_COMMAND, "unexpected OCR invocation")
        require(kwargs["env"]["OMP_THREAD_LIMIT"] == "1" and kwargs["timeout"] == 12,
                "OCR resource contract")
        with Image.open(BytesIO(kwargs["input"])) as pixels:
            require(pixels.mode == "L" and pixels.size == (640, 180)
                    and "synthetic_metadata" not in pixels.info, "OCR pixel sanitization")
        captured.append(hashlib.sha256(kwargs["input"]).hexdigest())
        return real_run(args, **kwargs)
    with patch.object(workspace_ocr.subprocess, "run", side_effect=checked_run):
        result = workspace_ocr.recognize(fixture.getvalue(), "image/png")
        require(result["text"] == "12345" and result["confirmation_required"] is True
                and result["verification_status"] == "unverified", "OCR result boundary")
        rejected(lambda: workspace_ocr.recognize(b"not an image", "image/png"), ValueError)
        oversized = BytesIO()
        Image.new("L", (3001, 1)).save(oversized, format="PNG")
        rejected(lambda: workspace_ocr.recognize(oversized.getvalue(), "image/png"), ValueError)
    require(len(captured) == 1, "invalid image reached OCR")
    version = real_run([TESSERACT, "--version"], capture_output=True, text=True,
                       check=True, timeout=5).stdout.splitlines()
    return {"fixture_sha256": hashlib.sha256(fixture.getvalue()).hexdigest(),
            "sanitized_pixels_sha256": captured[0],
            "font_sha256": hashlib.sha256(font_path.read_bytes()).hexdigest(),
            "tesseract_version": version, "result": result, "negative_controls": 2,
            "ocr_calls": 1}


def sat():
    from remetheon.research import pnp_external_satlib as c
    from remetheon.research.pnp_structural_kernel import Budget
    cases = [[[1, 2], [-1]], [[1, 2], [1, -2], [-1, 2], [-1, -2]], [[1], [-1]]]
    rows = []
    for f in cases:
        count = sum(all(any(bits[abs(l)-1] == (l > 0) for l in clause)
                        for clause in f) for bits in product((False, True), repeat=2))
        result = c.glucose(2, f)
        require(result["decision"] == ("sat" if count else "unsat"), "reference verdict")
        require(c.verify_external(2, f, result, Budget(seconds=5, max_steps=100000)),
                "SAT certificate replay")
        rows.append({"variables": 2, "clauses": f, "truth_table_models": count,
                     "result": result, "replayed": True})
    rejected(lambda: c.verify_external(2, cases[0],
             {"decision": "sat", "certificate": [False, False]}, Budget()), ValueError)
    rejected(lambda: c.verify_external(2, cases[0],
             {"decision": "unsat", "certificate": ["0"]}, Budget()), ValueError)
    return {"cases": rows, "negative_controls": 2}


def linear():
    c = importlib.import_module(OLD + ".research.external_linear_certificates")
    systems = [c.problem(1, [{"a": ["1"], "b": "1"}, {"a": ["-1"], "b": "0"}]),
               c.problem(1, [{"a": ["1"], "b": "0"}, {"a": ["-1"], "b": "-1"}])]
    rows = []
    for expected, system in zip(("sat", "unsat"), systems):
        candidate = c.z3_candidate(system, timeout_ms=2000)
        require(candidate["status"] == "candidate" and candidate["decision"] == expected,
                "Z3 candidate")
        cert = candidate["certificate"]
        replay = c.verify(system, cert, work_cap=100000)
        require(replay["status"] == "certificate_checked" and replay["decision"] == expected,
                "rational replay")
        values = [Fraction(v) for v in cert["values"]]
        a = [Fraction(r["a"][0]) for r in system["rows"]]
        b = [Fraction(r["b"]) for r in system["rows"]]
        if expected == "sat":
            require(all(x * values[0] <= y for x, y in zip(a, b)), "direct rational check")
        else:
            require(all(v >= 0 for v in values) and sum(x*v for x,v in zip(a,values)) == 0
                    and sum(y*v for y,v in zip(b,values)) < 0, "direct Farkas check")
        tampered = deepcopy(cert)
        tampered["values"] = ["2"] if expected == "sat" else ["0", "0"]
        require(c.verify(system, tampered, work_cap=100000)["status"] == "rejected",
                "bad rational certificate accepted")
        rows.append({"system": system, "candidate": candidate, "replay": replay,
                     "direct_check": True})
    return {"cases": rows, "negative_controls": 2}


def numerical():
    import numpy as np
    c = importlib.import_module(OLD + ".research.tect_x_zeta_tda_1m")
    features = c.parameter_features(8)
    require(set(features) == set(c.FAMILIES), "family coverage")
    for x in features.values():
        require(x.shape == (8, 2) and np.isfinite(x).all(), "feature data")
    require(np.array_equal(features["cycle_ihara"], np.tile(features["cycle_ihara"][0], (8, 1))),
            "Ihara alias control")
    square = np.array([[0.,0.], [1.,0.], [1.,1.], [0.,1.]])
    rows = []
    for radius, want in [(0.5, (4,0,0,0)), (1.01, (1,1,4,0)), (1.5, (1,0,6,4))]:
        r = c.rips_betti01(square, radius)
        got = tuple(r[k] for k in ("components","betti1","edges","triangles"))
        require(got == want and r["vertices"] == 4, "square topology control")
        rows.append({"radius": radius, "result": r})
    rejected(lambda: c.rips_betti01(square, -1), ValueError)
    return {"families": {k: v.tolist() for k,v in features.items()},
            "square_controls": rows, "negative_controls": 1,
            "scope": "finite numerical control; no million-row or theorem claim"}


PROFILES = {"baseline": baseline, "ai": ai, "ocr": ocr, "sat": sat,
            "linear": linear, "numerical": numerical}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=PROFILES, required=True)
    parser.add_argument("--checkout", type=Path, required=True)
    a = parser.parse_args()
    site = Path(sysconfig.get_path("purelib")).resolve()
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
            and sys.prefix != sys.base_prefix, "not isolated")
    checkout = a.checkout.resolve()
    require(not Path.cwd().resolve().is_relative_to(checkout)
            and all(not Path(p).resolve().is_relative_to(checkout) for p in sys.path if p),
            "checkout visible")
    require("OPENAI_API_KEY" not in os.environ, "inherited key")
    resource.setrlimit(resource.RLIMIT_CPU, (30, 35))
    resource.setrlimit(resource.RLIMIT_AS, (2*1024**3,)*2)
    resource.setrlimit(resource.RLIMIT_FSIZE, (4*1024**2,)*2)
    blocked = []
    def record_block(event):
        # Record names and stack locations only, not arguments or environment values.
        blocked.append({"event": event, "stack": [
            {"file": Path(f.filename).name, "line": f.lineno, "function": f.name}
            for f in traceback.extract_stack(limit=10)[:-1]]})
    def guard(event, args):
        if event in {"socket.connect", "socket.bind", "socket.sendto", "socket.getaddrinfo",
                     "socket.gethostbyname", "socket.gethostbyaddr", "socket.getnameinfo",
                     "os.system", "os.exec", "os.fork", "os.posix_spawn"}:
            record_block(event)
            raise RuntimeError("blocked operation")
        if event == "subprocess.Popen":
            executable, argv, _, _ = args
            if (a.profile != "ocr" or executable != TESSERACT
                    or argv not in (OCR_COMMAND, [TESSERACT, "--version"])):
                record_block(event)
                raise RuntimeError("unexpected subprocess")
    sys.addaudithook(guard)
    result = PROFILES[a.profile]()
    require(not blocked, "blocked operation attempted: " + json.dumps(blocked, sort_keys=True))
    loaded = {}
    for name, mod in sorted(sys.modules.items()):
        if name.split(".")[0] not in ROOTS:
            continue
        origin = Path(mod.__file__).resolve()
        require(origin.is_relative_to(site), "module outside installed package")
        loaded[name] = origin.relative_to(site).as_posix()
    require(loaded, "no installed module exercised")
    print(json.dumps({"profile": a.profile, "status": "passed", "result": result,
                      "installed_module_origins": loaded, "blocked_events": blocked},
                     sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
