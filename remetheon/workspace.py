"""Local stateless REMETHEON AI workspace; no account, storage or external requests."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from remetheon.workspace_ocr import MAX_IMAGE, recognize
from remetheon.workspace_tutor import tutor
from remetheon.workspace_verify import verify
from remetheon.workspace_practice import practice
from remetheon.workspace_evidence import evidence, MAX_PACKET

MAX_BODY = 4096
MAX_JSON_DEPTH = 16
MAX_JSON_NODES = 256
ASSETS = Path(__file__).with_name("workspace_assets")


def strict_json(raw):
    """Reject ambiguous JSON, nonfinite values and excessive structure."""
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result

    def nonfinite(value):
        raise ValueError("Nonfinite JSON number")

    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                           parse_constant=nonfinite)
    except RecursionError as error:
        raise ValueError("JSON too deeply nested") from error
    import math
    pending = [(value, 0)]
    nodes = 0
    while pending:
        item, depth = pending.pop()
        nodes += 1
        if nodes > MAX_JSON_NODES or depth > MAX_JSON_DEPTH:
            raise ValueError("JSON structure exceeds limits")
        if isinstance(item, dict):
            pending.extend((k, depth+1) for k in item)
            pending.extend((v, depth+1) for v in item.values())
        elif isinstance(item, list):
            pending.extend((v, depth+1) for v in item)
        elif isinstance(item, str):
            item.encode("utf-8", errors="strict")
        elif isinstance(item, float) and not math.isfinite(item):
            raise ValueError("Nonfinite JSON number")
    return value


def solve_problem(payload, solver=None):
    if (type(payload) is not dict or set(payload) != {"problem"}
            or type(payload["problem"]) is not str
            or not 1 <= len(payload["problem"].strip()) <= 512):
        raise ValueError("Enter a problem of 1–512 characters.")
    if solver is None:
        # Reject unsupported or oversized syntax consistently with the tutor.
        from remetheon.workspace_tutor import coefficients, canonical_equation
        problem = canonical_equation(*coefficients(payload["problem"].strip()))
        # Do not even construct the external-model adapter on this local path.
        from remetheon.agents import MultiAgentRemetheon
        native = MultiAgentRemetheon().solve(problem)
        result = {"answer": native["answer"],
                  "explanation": "A deterministic solver calculated the answer; the critic checked metadata and the verifier recomputed it.",
                  "verification_status": native["status"],
                  "evidence": [f"Critic: {native['critic']['status']}",
                               f"Verifier: {native['verifier']['status']}",
                               "Scope: supported linear equations"]}
    else:
        result = solver(payload["problem"].strip(), domain="mathematics").to_dict()
    # Explicitly retain the engine's actual verification status.
    return {k: result[k] for k in ("answer", "explanation", "verification_status", "evidence")}


class WorkspaceHandler(BaseHTTPRequestHandler):
    server_version = "REMETHEON"
    sys_version = ""

    def send_error(self, code, message=None, explain=None):
        self.json_response(code, {"error": "Request rejected"})

    def log_message(self, format, *args):
        pass  # do not log learner inputs

    def allowed_host(self):
        return self.headers.get_all("Host", []) == ["127.0.0.1:" + str(self.server.server_port)]

    def respond(self, status, body, content_type):
        self.close_connection = True
        self.send_response(status)
        self.send_header("Connection", "close")
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Permissions-Policy", "camera=(), geolocation=(), microphone=(self), payment=(), usb=()")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def json_response(self, status, data):
        self.respond(status, json.dumps(data, allow_nan=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        if not self.allowed_host():
            self.json_response(403, {"error": "Local host required"})
            return
        assets = {"/": ("index.html", "text/html; charset=utf-8"),
                  "/workspace.js": ("workspace.js", "text/javascript; charset=utf-8"),
                  "/notation.js": ("notation.js", "text/javascript; charset=utf-8"),
                  "/capture.js": ("capture.js", "text/javascript; charset=utf-8"),
                  "/canvas.js": ("canvas.js", "text/javascript; charset=utf-8"),
                  "/voice.js": ("voice.js", "text/javascript; charset=utf-8"),
                  "/tutor.js": ("tutor.js", "text/javascript; charset=utf-8"),
                  "/verify.js": ("verify.js", "text/javascript; charset=utf-8"),
                  "/practice.js": ("practice.js", "text/javascript; charset=utf-8"),
                  "/evidence.js": ("evidence.js", "text/javascript; charset=utf-8")}
        if self.path not in assets:
            self.json_response(404, {"error": "Not found"})
            return
        name, content_type = assets[self.path]
        self.respond(200, (ASSETS / name).read_bytes(), content_type)

    def do_POST(self):
        if (not self.allowed_host() or self.headers.get_all("Origin", []) !=
                ["http://127.0.0.1:" + str(self.server.server_port)]):
            self.json_response(403, {"error": "Same-origin request required"})
            return
        fetch_site = self.headers.get_all("Sec-Fetch-Site", [])
        if fetch_site and fetch_site != ["same-origin"]:
            self.json_response(403, {"error": "Same-origin request required"})
            return
        if self.path not in ("/api/solve", "/api/ocr", "/api/tutor", "/api/verify-steps", "/api/practice", "/api/evidence"):
            self.json_response(404, {"error": "Not found"})
            return
        ocr = self.path == "/api/ocr"
        types = self.headers.get_all("Content-Type", [])
        if len(types) != 1 or types[0] not in (("image/png", "image/jpeg") if ocr else ("application/json",)):
            self.json_response(415, {"error": "Unsupported content type"})
            return
        lengths = self.headers.get_all("Content-Length", [])
        if self.headers.get("Transfer-Encoding") or len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0]) > 7:
            self.json_response(400, {"error": "Invalid request length"})
            return
        size = int(lengths[0])
        limit = MAX_IMAGE if ocr else MAX_PACKET if self.path == "/api/evidence" else MAX_BODY
        if not 1 <= size <= limit:
            self.json_response(413, {"error": "Request too large"})
            return
        try:
            raw = self.rfile.read(size)
            if len(raw) != size:
                raise ValueError("Incomplete request")
            if ocr:
                self.json_response(200, recognize(raw, types[0]))
                return
            data = strict_json(raw)
            handler = {"/api/tutor": tutor, "/api/verify-steps": verify, "/api/practice": practice, "/api/evidence": evidence, "/api/solve": solve_problem}[self.path]
            self.json_response(200, handler(data))
        except (ValueError, TypeError, KeyError, ArithmeticError):
            self.json_response(400, {"error": "Unsupported or invalid input"})
        except (OSError, RuntimeError):
            self.json_response(503, {"error": "Local processing unavailable"})


class LocalServer(HTTPServer):
    def __init__(self, server_address, handler, bind_and_activate=True):
        if server_address[0] != "127.0.0.1":
            raise ValueError("Workspace must bind to IPv4 loopback")
        super().__init__(server_address, handler, bind_and_activate)

    def handle_error(self, request, client_address):
        # Do not emit tracebacks containing learner input or local paths.
        pass

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(5)
        return connection, address


def main():
    with LocalServer(("127.0.0.1", 8001), WorkspaceHandler) as server:
        print("REMETHEON AI workspace: http://127.0.0.1:8001")
        server.serve_forever()


if __name__ == "__main__":
    main()
