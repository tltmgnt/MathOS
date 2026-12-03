import tempfile
import unittest
from pathlib import Path
import zipfile

from tools import dependency_review_evidence as d


class ReviewTests(unittest.TestCase):
    def test_wheel_identity_notices_and_native_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "demo-1.0-py3-none-any.whl"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("demo-1.0.dist-info/METADATA",
                           "Metadata-Version: 2.4\nName: demo\nVersion: 1.0\n"
                           "License-Expression: MIT\nLicense-File: LICENSE\n\n")
                z.writestr("demo-1.0.dist-info/licenses/LICENSE", b"notice")
                z.writestr("demo.libs/libdemo.so.1", b"native fixture")
            pin = {"bytes": p.stat().st_size, "sha256": d.build.sha(p.read_bytes())}
            r = d.inspect_wheel(p, pin, ["test"])
            self.assertEqual(r["purl"], "pkg:pypi/demo@1.0")
            self.assertEqual(r["license_expression"], "MIT")
            self.assertEqual(r["missing_declared_notice_paths"], [])
            self.assertEqual(len(r["notice_files"]), 1)
            self.assertEqual(len(r["native_filename_candidates"]), 1)
            self.assertEqual(r["license_disposition"], "manual_review_required")
            with self.assertRaises(ValueError):
                d.inspect_wheel(p, dict(pin, sha256="0"*64), ["test"])

    def test_unsafe_member(self):
        self.assertFalse(d.safe_member("../outside"))
        self.assertFalse(d.safe_member("/absolute"))
        self.assertTrue(d.safe_member("demo/license.txt"))

    def test_advisory_pagination(self):
        calls = []
        def fetch(q):
            calls.append(q)
            return ({"vulns": [{"id": "TEST-A"}], "next_page_token": "next"}
                    if len(calls) == 1 else {"vulns": [{"id": "TEST-B"}]})
        result = d.query_package("demo", "1.0", fetch)
        self.assertEqual(result["advisory_ids"], ["TEST-A", "TEST-B"])
        self.assertEqual(calls[0], {"package": {"ecosystem": "PyPI", "name": "demo"},
                                    "version": "1.0"})
        self.assertEqual(calls[1]["page_token"], "next")
        self.assertEqual(d.query_package("demo", "1.0", lambda q: {})["advisory_ids"], [])

    def test_incomplete_not_clean(self):
        for response in ({"error": "rate limited"}, {"vulns": None},
                         {"vulns": [{}]}, {"next_page_token": "repeat"}):
            with self.assertRaises(ValueError):
                d.query_package("demo", "1.0", lambda q: response)
        def unavailable(q):
            raise TimeoutError
        with self.assertRaises(TimeoutError):
            d.query_package("demo", "1.0", unavailable)


if __name__ == "__main__":
    unittest.main()
