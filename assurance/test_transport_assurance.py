"""Independent loopback transport controls, no worker or kernel execution."""
import hashlib
import os
from pathlib import Path
import socket
import ssl
import subprocess
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from mathos.research import envelope_transport as t


class TransportAssurance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root = Path(cls.tmp.name)
        def openssl(*args):
            subprocess.run(['openssl', *args], cwd=cls.root, check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
        openssl('req','-x509','-newkey','rsa:2048','-nodes','-keyout','ca.key','-out','ca.pem',
                '-days','1','-subj','/CN=Assurance Test CA','-addext','basicConstraints=critical,CA:TRUE')
        for name in ('a','b'):
            openssl('req','-new','-newkey','rsa:2048','-nodes','-keyout',name+'.key',
                    '-out',name+'.csr','-subj','/CN='+name+'.test')
            (cls.root/(name+'.ext')).write_text('basicConstraints=critical,CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth,clientAuth\nsubjectAltName=DNS:'+name+'.test\n')
            openssl('x509','-req','-in',name+'.csr','-CA','ca.pem','-CAkey','ca.key',
                    '-CAcreateserial','-out',name+'.pem','-days','1','-extfile',name+'.ext')
            (cls.root/(name+'.key')).chmod(0o600)

    def opts(self, name):
        return dict(ca=self.root/'ca.pem',cert=self.root/(name+'.pem'),key=self.root/(name+'.key'))

    def pin(self,name):
        return hashlib.sha256(ssl.PEM_cert_to_DER_cert((self.root/(name+'.pem')).read_text())).hexdigest()

    def transfer(self, tag, *, sender='a', receiver='b', wrong_client=False, wrong_server=False,
                 wrong_name=False, existing=False, lost_ack=False):
        source=self.root/(tag+'.src'); destination=self.root/(tag+'.dst')
        raw=b'synthetic transport bytes\x00\xff' * 4096
        source.write_bytes(raw)
        if existing: destination.write_bytes(b'preserve')
        digest=hashlib.sha256(raw).hexdigest(); result=[]; sent=None; error=None
        context=t._context(**self.opts(receiver),server=True)
        original=t._send
        def send(sock,data,deadline):
            if lost_ack and data.startswith(t.ACK): raise OSError('simulated ack loss')
            return original(sock,data,deadline)
        with socket.socket() as listener, patch.object(t,'_send',side_effect=send):
            listener.bind(('127.0.0.1',0)); listener.listen(1)
            def serve():
                try:
                    result.append(t._accept_one(listener,context=context,
                        peer_pin=bytes.fromhex('0'*64 if wrong_client else self.pin(sender)),
                        destination=destination,expected=bytes.fromhex(digest),deadline=time.monotonic()+5))
                except Exception as exc: result.append(exc)
            th=threading.Thread(target=serve); th.start()
            try:
                sent=t.send_file(address='127.0.0.1',port=listener.getsockname()[1],
                    server_name='wrong.test' if wrong_name else receiver+'.test', **self.opts(sender),
                    peer_pin='0'*64 if wrong_server else self.pin(receiver),source=source,expected_sha=digest)
            except (OSError,ValueError) as exc: error=exc
            finally: th.join(8)
            self.assertFalse(th.is_alive())
        self.assertEqual(len(result),1)
        if any((wrong_client,wrong_server,wrong_name,existing,lost_ack)):
            self.assertIsNotNone(error); self.assertIsInstance(result[0],Exception)
            if existing: self.assertEqual(destination.read_bytes(),b'preserve')
            elif lost_ack: self.assertEqual(destination.read_bytes(),raw)
            else: self.assertFalse(destination.exists())
        else:
            self.assertIsNone(error); self.assertEqual(destination.read_bytes(),raw)
            self.assertEqual(destination.stat().st_mode & 0o777,0o600)
            for receipt in (sent,result[0]):
                self.assertEqual(receipt['tls'],'TLSv1.3'); self.assertEqual(receipt['sha256'],digest)
                self.assertFalse(receipt['central_proof_admitted'])
                self.assertFalse(receipt['envelope_authentication_performed'])
        self.assertFalse(list(self.root.glob('.mathos-transfer-*')))

    def test_bidirectional(self):
        self.transfer('forward'); self.transfer('reverse',sender='b',receiver='a')
        print('2 actual TLS 1.3 transfers, exact bytes, no mathematical admission')

    def test_peer_identity(self):
        self.transfer('bad-client',wrong_client=True)
        self.transfer('bad-server',wrong_server=True)
        self.transfer('bad-name',wrong_name=True)
        print('3 actual TLS identity mismatch controls rejected')

    def test_publication(self):
        self.transfer('existing',existing=True)
        self.transfer('lost-ack',lost_ack=True)
        print('Existing destination preserved; simulated ACK loss leaves published bytes')

    def test_local_input_guards(self):
        for address in ('8.8.8.8','::1','example.invalid'):
            with self.assertRaises(ValueError): t._address(address)
        for port in (True,1023,65536):
            with self.assertRaises(ValueError): t._port(port)
        for digest in ('0'*63,'A'*64):
            with self.assertRaises(ValueError): t._digest(digest)
        for size in (0,t.MAX_BYTES+1):
            p=self.root/('size-'+str(size));p.write_bytes(b'x'*size)
            with self.assertRaises(ValueError): t._payload(p)
        p=self.root/'public.key'; p.write_bytes(b'dummy');p.chmod(0o644)
        with self.assertRaises(ValueError): t._private_key(p)
        print('11 local malformed inputs rejected')

if __name__=='__main__': unittest.main()
