import importlib.util
import importlib.machinery
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from unittest.mock import patch

from remetheon.research import atga_synthesis as syn
from remetheon.research import atga_execute as ex


class SynthesisTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "subject"
        self.root.mkdir()
        (self.root / "mathos").mkdir()
        (self.root / syn.WEB).write_text(syn.ANCHOR + "\n")
        for args in (("init",), ("config", "user.email", "fixture@example.invalid"),
                     ("config", "user.name", "fixture"), ("add", "."), ("commit", "-m", "baseline")):
            subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)
        self.checkout = os.environ.get("ATGA_TRU_CHECKOUT", "mock")
        if self.checkout == "mock":
            mock = patch.object(syn.planner, "plan", return_value={"digest": "a" * 64,
                                "body": {"tasks": [{"gate": "workspace", "status": "review-required"}]}})
            mock.start()
            self.addCleanup(mock.stop)

    def test_multi_file_replay_and_no_mutation(self):
        packet = syn.synthesize(self.checkout, self.root)
        body = packet["body"]
        self.assertEqual(len(body["files"]), 4)
        self.assertEqual(sum(r["operation"] == "add" for r in body["files"]), 3)
        self.assertTrue(syn.verify(self.checkout, self.root, packet))
        self.assertEqual((self.root / syn.WEB).read_text(), syn.ANCHOR + "\n")
        self.assertFalse((self.root / "mathos/workspace.py").exists())
        self.assertFalse(body["execution_authorized"])
        self.assertEqual(body["verified_gate_count"], 0)

    def test_dirty_and_rehashed_candidate_rejected(self):
        packet = syn.synthesize(self.checkout, self.root)
        packet["body"]["files"][0]["content"] = "forged"
        packet["digest"] = ex.fingerprint(packet["body"])
        self.assertFalse(syn.verify(self.checkout, self.root, packet))
        (self.root / syn.WEB).write_text("changed")
        with self.assertRaises(ValueError):
            syn.synthesize(self.checkout, self.root)

    def test_reviewed_template_native_http(self):
        packet = syn.synthesize(self.checkout, self.root)
        stage = self.root.parent / "candidate"
        ex.stage(stage, {r["path"]: r["content"].encode() for r in packet["body"]["files"]})
        # Only committed, repository-authored template code is loaded here.
        path = stage / "mathos/workspace.py"
        loader = importlib.machinery.SourceFileLoader("workspace_fixture", str(path))
        module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
        loader.exec_module(module)
        result = module.solve_problem({"problem": "2x + 5 = 13"})
        self.assertEqual(result["answer"], "4")
        self.assertEqual(result["verification_status"], "verified")
        with self.assertRaises(ValueError):
            module.solve_problem({"problem": "x^2=4"})
        with module.LocalServer(("127.0.0.1", 0), module.WorkspaceHandler) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                host = "127.0.0.1:" + str(server.server_port)
                def request(method, url, body=None, headers=None):
                    conn = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                    try:
                        conn.request(method, url, body, headers or {})
                        response = conn.getresponse()
                        return response.status, response.getheader("Cache-Control"), response.read()
                    finally:
                        conn.close()
                status, cache, html = request("GET", "/")
                self.assertEqual((status, cache), (200, "no-store"))
                self.assertIn(b'label for="problem"', html)
                self.assertIn(b"@media", html)
                self.assertEqual(request("GET", "/", headers={"Host": "evil.invalid"})[0], 403)
                self.assertEqual(request("GET", "/../../etc/passwd")[0], 404)
                headers = {"Origin": "http://" + host, "Content-Type": "application/json"}
                payload = json.dumps({"problem": "2x + 5 = 13"})
                self.assertEqual(request("POST", "/api/solve", payload, {"Content-Type": "application/json"})[0], 403)
                status, cache, data = request("POST", "/api/solve", payload, headers)
                self.assertEqual((status, cache), (200, "no-store"))
                self.assertEqual(json.loads(data)["answer"], "4")
                self.assertEqual(request("POST", "/api/solve", "x" * 4097, headers)[0], 413)
            finally:
                server.shutdown()
                worker.join(timeout=5)

    def test_page_memory_and_safe_rendering_contract(self):
        script = (syn.TEMPLATES / "workspace.js.txt").read_text()
        self.assertIn("history.length=0", script)
        self.assertIn("generation", script)
        self.assertIn("textContent", script)
        for forbidden in ("innerHTML", "localStorage", "sessionStorage", "document.cookie"):
            self.assertNotIn(forbidden, script)


if __name__ == "__main__":
    unittest.main()
