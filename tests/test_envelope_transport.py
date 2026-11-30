"""Actual loopback TLS 1.3 mutual authentication with disposable test PKI."""
import hashlib
import os
from pathlib import Path
import shutil
import socket
import ssl
import struct
import subprocess
import tempfile
import threading
import time
import unittest

from mathos.research import envelope_transport as t


@unittest.skipUnless(os.name=="posix" and ssl.HAS_TLSv1_3 and shutil.which("openssl"),
                     "requires POSIX and OpenSSL TLS 1.3")
class TransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.root=Path(cls.temp.name)
        def openssl(*args):
            subprocess.run(["openssl",*args],cwd=cls.root,check=True,
                           stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=20)
        openssl("req","-x509","-newkey","rsa:2048","-nodes","-keyout","ca.key",
                "-out","ca.pem","-days","1","-subj","/CN=MathOS test CA",
                "-addext","basicConstraints=critical,CA:TRUE")
        for name,usage in (("server","serverAuth"),("client","clientAuth"),("other","clientAuth")):
            openssl("req","-new","-newkey","rsa:2048","-nodes","-keyout",name+".key",
                    "-out",name+".csr","-subj","/CN="+name)
            ext=cls.root/(name+".ext")
            ext.write_text("basicConstraints=critical,CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\n"
                           +"extendedKeyUsage="+usage+"\nsubjectAltName=DNS:"+name+".test\n")
            openssl("x509","-req","-in",name+".csr","-CA","ca.pem","-CAkey","ca.key",
                    "-CAcreateserial","-out",name+".pem","-days","1","-extfile",name+".ext")
            (cls.root/(name+".key")).chmod(0o600)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def pin(self,name):
        return hashlib.sha256(ssl.PEM_cert_to_DER_cert(
            (self.root/(name+".pem")).read_text())).hexdigest()

    def options(self,name):
        return dict(ca=self.root/"ca.pem",cert=self.root/(name+".pem"),
                    key=self.root/(name+".key"))

    def exchange(self,*,server_pin=None,client_pin=None,server_name="server.test",
                 client="client",expected=None,raw=b'{"signed":"opaque test bytes"}',
                 wire=None,existing=False):
        with tempfile.TemporaryDirectory(dir=self.root) as d:
            folder=Path(d)
            source=folder/"input"
            source.write_bytes(raw)
            out=folder/"output"
            if existing:
                out.write_bytes(b"keep")
            digest=hashlib.sha256(raw).hexdigest()
            expected=expected or digest
            ctx=t._context(**self.options("server"),server=True)
            received=[]
            with socket.socket() as listener:
                listener.bind(("127.0.0.1",0))
                listener.listen(1)
                port=listener.getsockname()[1]
                def server():
                    try:
                        received.append(t._accept_one(listener,context=ctx,
                            peer_pin=bytes.fromhex(client_pin or self.pin("client")),
                            destination=out,expected=bytes.fromhex(expected),
                            deadline=time.monotonic()+5))
                    except (OSError,ValueError) as exc:
                        received.append(exc)
                thread=threading.Thread(target=server,daemon=True)
                thread.start()
                try:
                    if wire is None:
                        sent=t.send_file(address="127.0.0.1",port=port,server_name=server_name,
                            **self.options(client),peer_pin=server_pin or self.pin("server"),
                            source=source,expected_sha=digest)
                    else:
                        c=t._context(**self.options(client),server=False)
                        with socket.create_connection(("127.0.0.1",port),timeout=3) as sock:
                            with c.wrap_socket(sock,server_hostname=server_name) as tls:
                                tls.sendall(wire)
                                tls.recv(64)
                        sent=None
                except (OSError,ValueError) as exc:
                    sent=exc
                thread.join(7)
                self.assertFalse(thread.is_alive())
                self.assertEqual(len(received),1)
            return sent,received[0],out.read_bytes() if out.exists() else None,(
                out.stat().st_mode & 0o777 if out.exists() else None)

    def test_real_mutual_tls_and_digest(self):
        sent,got,raw,mode=self.exchange()
        self.assertEqual(sent["sha256"],got["sha256"])
        self.assertEqual(sent["tls"],"TLSv1.3")
        self.assertEqual(raw,b'{"signed":"opaque test bytes"}')
        self.assertEqual(mode,0o600)
        self.assertFalse(got["central_proof_admitted"])

    def test_wrong_server_pin_and_hostname(self):
        for kwargs in ({"server_pin":"0"*64},{"server_name":"wrong.test"}):
            sent,got,raw,_=self.exchange(**kwargs)
            self.assertIsInstance(sent,(OSError,ValueError))
            self.assertIsInstance(got,(OSError,ValueError))
            self.assertIsNone(raw)

    def test_wrong_client_pin_even_with_trusted_ca(self):
        sent,got,raw,_=self.exchange(client="other")
        self.assertIsInstance(sent,(OSError,ValueError))
        self.assertIsInstance(got,ValueError)
        self.assertIsNone(raw)

    def test_digest_budget_and_no_overwrite(self):
        for kwargs in ({"expected":"0"*64},{"existing":True}):
            sent,got,raw,_=self.exchange(**kwargs)
            self.assertIsInstance(sent,(OSError,ValueError))
            self.assertIsInstance(got,(OSError,ValueError))
            self.assertEqual(raw,b"keep" if kwargs.get("existing") else None)
        digest=hashlib.sha256(b"x").digest()
        for wire in (t.MAGIC+struct.pack("!I",t.MAX_BYTES+1)+digest,
                     t.MAGIC+struct.pack("!I",1)+digest+b"y"):
            _,got,raw,_=self.exchange(raw=b"x",wire=wire)
            self.assertIsInstance(got,(OSError,ValueError))
            self.assertIsNone(raw)

    def test_missing_client_certificate(self):
        with tempfile.TemporaryDirectory(dir=self.root) as d:
            out=Path(d)/"output"
            context=t._context(**self.options("server"),server=True)
            errors=[]
            with socket.socket() as listener:
                listener.bind(("127.0.0.1",0))
                listener.listen(1)
                def server():
                    try:
                        t._accept_one(listener,context=context,
                            peer_pin=bytes.fromhex(self.pin("client")),destination=out,
                            expected=b"\0"*32,deadline=time.monotonic()+5)
                    except (OSError,ValueError) as exc:
                        errors.append(exc)
                thread=threading.Thread(target=server,daemon=True)
                thread.start()
                c=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                c.minimum_version=ssl.TLSVersion.TLSv1_3
                c.load_verify_locations(cafile=str(self.root/"ca.pem"))
                try:
                    with socket.create_connection(listener.getsockname(),timeout=3) as sock:
                        with c.wrap_socket(sock,server_hostname="server.test") as tls:
                            tls.sendall(b"bad")
                            tls.recv(64)
                except OSError:
                    pass
                thread.join(7)
                self.assertFalse(thread.is_alive())
            self.assertEqual(len(errors),1)
            self.assertFalse(out.exists())

    def test_private_address_and_key_permissions(self):
        for address in ("0.0.0.0","8.8.8.8","example.org","::1"):
            with self.assertRaises(ValueError):
                t._address(address)
        with tempfile.TemporaryDirectory(dir=self.root) as d:
            key=Path(d)/"key"
            key.write_text("test")
            key.chmod(0o644)
            with self.assertRaises(ValueError):
                t._private_key(key)
        with self.assertRaises(SystemExit):
            t.main(["send","--address","127.0.0.1","--port","8765","--ca","a",
                "--cert","b","--key","c","--peer-pin","0"*64,
                "--expected-sha256","0"*64,"--file","d","--server-name","server.test"])


if __name__=="__main__":
    unittest.main()
