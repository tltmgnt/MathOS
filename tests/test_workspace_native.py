"""Native workspace checks on the implemented module, not synthesis templates."""
import json
from http.client import HTTPConnection
import threading
import unittest

from remetheon.workspace import LocalServer, WorkspaceHandler, solve_problem


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.server = LocalServer(("127.0.0.1", 0), WorkspaceHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.close_server)
        self.origin = "http://127.0.0.1:" + str(self.server.server_port)

    def close_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def request(self, method, path, body=None, headers=None):
        conn = HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        try:
            conn.request(method, path, body, headers or {})
            r = conn.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            conn.close()

    def solve(self, equation):
        return self.request("POST", "/api/solve", json.dumps({"problem": equation}),
                            {"Origin": self.origin, "Content-Type": "application/json"})

    def test_actual_solver_cases(self):
        for eq, answer in (("2x + 5 = 13", "4"), ("3x = 1", "1/3"), ("-3x + 4 = 2", "2/3"),
                           ("0x = 0", "Infinitely many solutions"), ("0x = 1", "No solution")):
            with self.subTest(eq=eq):
                result = solve_problem({"problem": eq})
                self.assertEqual(result["answer"], answer)
                self.assertEqual(result["verification_status"], "verified")
                self.assertTrue(result["evidence"])

    def test_http_native_solver(self):
        status, headers, body = self.solve("3x = 1")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        result = json.loads(body)
        self.assertEqual(result["answer"], "1/3")
        self.assertEqual(result["verification_status"], "verified")
        self.assertNotIn("Set-Cookie", headers)

    def test_invalid_and_unsupported_input(self):
        for eq in ("x^2=4", "", "x" * 513):
            with self.subTest(eq=eq[:20]):
                self.assertEqual(self.solve(eq)[0], 400)
        for payload in ("{", "null", '{"problem": 4}', '{"problem":"x=1","other":true}'):
            self.assertEqual(self.request("POST", "/api/solve", payload,
                              {"Origin": self.origin, "Content-Type": "application/json"})[0], 400)

    def test_host_origin_and_path_boundaries(self):
        self.assertEqual(self.request("GET", "/", headers={"Host": "evil.invalid"})[0], 403)
        self.assertEqual(self.request("GET", "/../../etc/passwd")[0], 404)
        body = '{"problem":"x=1"}'
        for origin in (None, "https://evil.invalid"):
            headers = {"Content-Type": "application/json"}
            if origin:
                headers["Origin"] = origin
            self.assertEqual(self.request("POST", "/api/solve", body, headers)[0], 403)
        self.assertEqual(self.request("POST", "/api/solve", body,
                         {"Origin": self.origin, "Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.request("POST", "/api/solve", "x" * 4097,
                         {"Origin": self.origin, "Content-Type": "application/json"})[0], 413)

    def test_native_assets_and_headers(self):
        status, headers, html = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
        self.assertIn(b'label for="problem"', html)
        self.assertIn(b'aria-live="polite"', html)
        self.assertIn(b'src="/workspace.js"', html)
        status, headers, script = self.request("GET", "/workspace.js")
        self.assertEqual(status, 200)
        self.assertIn(b"textContent", script)
        self.assertIn(b"history.length=0", script)
        for item in (b"innerHTML", b"localStorage", b"sessionStorage", b"document.cookie"):
            self.assertNotIn(item, script)

    def test_notation_asset_and_scope(self):
        status, headers, script = self.request("GET", "/notation.js")
        self.assertEqual(status, 200)
        self.assertIn("javascript", headers["Content-Type"])
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertIn(b"createElementNS", script)
        self.assertIn(b"Math/MathML", script)
        self.assertEqual(self.solve("x=1/2")[0], 400)
        self.assertEqual(self.solve("sqrt(x)=2")[0], 400)

    def test_tutor_http_contract(self):
        headers = {"Origin": self.origin, "Content-Type": "application/json"}
        body = json.dumps({"problem":"3x=1","action":"check-answer","answer":"2/6"})
        self.assertEqual(self.request("POST", "/api/tutor", body)[0], 403)
        status, response, data = self.request("POST", "/api/tutor", body, headers)
        self.assertEqual(status, 200)
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertTrue(json.loads(data)["correct"])
        self.assertEqual(self.request("POST", "/api/tutor", '{"problem":"x^2=4","action":"derive"}', headers)[0], 400)

    def test_proof_http_contract(self):
        headers = {"Origin": self.origin, "Content-Type": "application/json"}
        body = json.dumps({"problem":"2x=8","steps":[{"rule":"divide","operand":"2","equation":"x=4"}]})
        self.assertEqual(self.request("POST", "/api/verify-steps", body)[0], 403)
        status, response, data = self.request("POST", "/api/verify-steps", body, headers)
        self.assertEqual(status, 200)
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertEqual(json.loads(data)["status"], "verified-complete")
        self.assertEqual(self.request("POST", "/api/verify-steps", '{"problem":"x=1/0","steps":[{"rule":"simplify","equation":"x=1"}]}', headers)[0], 400)

    def test_practice_http_contract(self):
        headers = {"Origin": self.origin, "Content-Type": "application/json"}
        body = json.dumps({"action":"grade","skill":"isolate","index":0,"answer":"1"})
        self.assertEqual(self.request("POST", "/api/practice", body)[0], 403)
        status, response, data = self.request("POST", "/api/practice", body, headers)
        self.assertEqual(status, 200)
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertTrue(json.loads(data)["correct"])
        self.assertEqual(self.request("POST", "/api/practice", '{"action":"exercise","skill":"isolate","index":60}', headers)[0], 400)

    def test_evidence_http_contract(self):
        headers = {"Origin": self.origin, "Content-Type": "application/json"}
        body = json.dumps({"action":"create","proof":{"problem":"2x=8","steps":[
            {"rule":"divide","operand":"2","equation":"x=4"}]}})
        self.assertEqual(self.request("POST","/api/evidence",body)[0],403)
        status, response, data = self.request("POST","/api/evidence",body,headers)
        self.assertEqual(status,200)
        self.assertEqual(response["Cache-Control"],"no-store")
        packet=json.loads(data)
        self.assertEqual(packet["provenance"],"unattested")
        self.assertEqual(self.request("POST","/api/evidence",
            json.dumps({"action":"replay","packet":packet["packet"]}),headers)[0],200)

    def test_no_shared_result_state(self):
        first = self.solve("x = 41")
        second = self.solve("x = 7")
        self.assertEqual(json.loads(first[2])["answer"], "41")
        self.assertEqual(json.loads(second[2])["answer"], "7")
        self.assertEqual(self.request("GET", "/")[0], 200)
        self.assertNotIn(b"x = 41", self.request("GET", "/")[2])


if __name__ == "__main__":
    unittest.main()
