import tempfile
import unittest
from pathlib import Path
import zipfile

from tools import verify_evidence_archive as v


class ArchiveTests(unittest.TestCase):
    def fixture(self, root, files, manifest=True):
        path = root / 'probe.zip'
        with zipfile.ZipFile(path, 'w') as z:
            for name, raw in files.items():
                z.writestr(name, raw)
            if manifest:
                z.writestr('SHA256SUMS', manifest if isinstance(manifest, bytes) else
                           ''.join(v.sha(raw) + '  ' + name + '\n' for name, raw in files.items()))
        with zipfile.ZipFile(path) as z:
            entry = dict(artifact_id=1, size_bytes=path.stat().st_size,
                         archive_sha256=v.sha(path.read_bytes()), member_count=len(z.namelist()),
                         inner_manifest_sha256=v.sha(z.read('SHA256SUMS')) if manifest else None)
        return path, entry

    def test_verified_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            p, e = self.fixture(Path(tmp), {'a.json': b'{}', 'nested/b.json': b'[]'})
            self.assertEqual(v.verify(p, e)['inner_hashes_checked'], 2)

    def test_tampered_zip_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            p, e = self.fixture(Path(tmp), {'a': b'a'})
            e['archive_sha256'] = '0' * 64
            with self.assertRaisesRegex(ValueError, 'ZIP digest'):
                v.verify(p, e)

    def test_manifest_coverage_and_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            p, e = self.fixture(Path(tmp), {'a': b'a', 'b': b'b'},
                                (v.sha(b'a') + '  a\n').encode())
            with self.assertRaisesRegex(ValueError, 'incomplete inner manifest'):
                v.verify(p, e)
            p, e = self.fixture(Path(tmp), {'a': b'a'}, ('0' * 64 + '  a\n').encode())
            with self.assertRaisesRegex(ValueError, 'inner digest mismatch'):
                v.verify(p, e)

    def test_unsafe_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            p, e = self.fixture(Path(tmp), {'../escape': b'a'}, False)
            with self.assertRaisesRegex(ValueError, 'unsafe ZIP member'):
                v.verify(p, e)

    def test_baseline_substitution_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p, e = self.fixture(root, {'a': b'a'})
            e['artifact_id'] = v.BASELINE
            with self.assertRaisesRegex(ValueError, 'baseline pin changed'):
                v.restore(root, [e], root / 'restore')
            self.assertFalse((root / 'restore').exists())


if __name__ == '__main__':
    unittest.main()
