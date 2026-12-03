import unittest
from unittest.mock import patch
import threading
from http.client import HTTPConnection
from remetheon.workspace import LocalServer, WorkspaceHandler, strict_json, solve_problem


class PrivacyTests(unittest.TestCase):
    def test_strict_json(self):
        self.assertEqual(strict_json(b'{"problem":"x=1"}'), {"problem":"x=1"})
        for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":1e999}', b'"\\ud800"',
                    b'['*40+b'0'+b']'*40, b'['+b'0,'*256+b'0]'):
            with self.subTest(raw=raw[:30]), self.assertRaises(ValueError):
                strict_json(raw)

    def test_nonloopback_rejected(self):
        for host in ("0.0.0.0", "::", "localhost"):
            with self.assertRaises(ValueError):
                LocalServer((host,0),WorkspaceHandler,bind_and_activate=False)

    def test_native_solver_never_constructs_external_adapter(self):
        with patch("remetheon.ai_engine.AIEngine.__init__",side_effect=AssertionError("external adapter")):
            self.assertEqual(solve_problem({"problem":"2x=8"})["answer"],"4")

    def test_response_headers_and_cross_site_rejection(self):
        with LocalServer(("127.0.0.1",0),WorkspaceHandler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            def request(method,path,body=None,headers=None):
                conn=HTTPConnection("127.0.0.1",server.server_port,timeout=5)
                try:
                    conn.request(method,path,body,headers or {})
                    response=conn.getresponse()
                    return response.status,dict(response.getheaders()),response.read()
                finally:
                    conn.close()
            try:
                status,h,body=request("GET","/")
                self.assertEqual(status,200)
                self.assertEqual(h["Cache-Control"],"no-store")
                self.assertEqual(h["X-Frame-Options"],"DENY")
                self.assertEqual(h["Cross-Origin-Resource-Policy"],"same-origin")
                self.assertIn("camera=()",h["Permissions-Policy"])
                self.assertNotIn("Set-Cookie",h)
                self.assertNotIn("Python",h["Server"])
                origin="http://127.0.0.1:"+str(server.server_port)
                headers={"Origin":origin,"Content-Type":"application/json","Sec-Fetch-Site":"cross-site"}
                self.assertEqual(request("POST","/api/solve",'{"problem":"x=1"}',headers)[0],403)
                headers["Sec-Fetch-Site"]="same-origin"
                self.assertEqual(request("POST","/api/solve",'{"problem":"x=1","problem":"x=2"}',headers)[0],400)
                status,h,body=request("PUT","/private-fixture")
                self.assertEqual(status,501)
                self.assertNotIn(b"private-fixture",body)
                self.assertEqual(h["Cache-Control"],"no-store")
            finally:
                server.shutdown()
                thread.join(timeout=5)


if __name__=="__main__":
    unittest.main()
