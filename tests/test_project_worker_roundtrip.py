"""Real pinned Lean, separate stores, subprocess worker and bidirectional loopback mTLS.

This is a synthetic single-host integration test, not independent or hosted evidence.
No production database, provider credential, or non-loopback address is used.
"""
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest

from apps.tect_x_faculty_review import app, project_access, project_workers
from remetheon.memory.theorem_memory import TheoremMemory
from mathos.research.research_acceleration import GapAgenda
from mathos.research import envelope_transport as tls, managed_worker_cli as files

TRUE={"nodes":[{"op":"const","name":"True"}],"root":0}
TERM={"nodes":[{"op":"const","name":"True.intro"}],"root":0}


@unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
class ProjectRoundTrip(unittest.TestCase):
    def setUp(self):
        # The opted-in acceptance test must fail, not silently skip, if an
        # expected runtime dependency is absent.
        self.assertTrue(sys.platform.startswith("linux"))
        self.assertTrue(ssl.HAS_TLSv1_3)
        self.assertIsNotNone(shutil.which("openssl"))
        self.assertIsNotNone(shutil.which("lean"))
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()
        self.review=self.root/"review.sqlite"
        app.init_db(self.review,app.DEFAULT_SEED)
        app.create_user(self.review,"admin@example.invalid","Synthetic admin",
                        "OnlySyntheticTest2026!","admin")
        self.review.chmod(0o600)
        self.paths=[self.root/name for name in ("alpha.sqlite","beta.sqlite","worker.sqlite")]
        for path in self.paths:
            memory=TheoremMemory(path,timeout=20)
            try:
                if path==self.paths[2]:
                    memory.admit(TRUE,{"kind":"term","term":TERM})
                else:
                    job=GapAgenda(memory).submit("Navier-Stokes","weak_compactness",TRUE)
                    if hasattr(self,"job"):
                        self.assertEqual(job,self.job)
                    self.job=job
            finally:
                memory.close()
            path.chmod(0o600)
        self.config=self.root/"projects.json"
        files.write(self.config,{"version":project_access.VERSION,"projects":[
            {"id":name,"generation":secrets.token_hex(16),"database":str(path)}
            for name,path in zip(("alpha","beta"),self.paths)]})
        self.seed=secrets.token_bytes(32)
        self.make_pki()

    def openssl(self,*args):
        subprocess.run(["openssl",*args],cwd=self.root,check=True,
                       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=20)

    def make_pki(self):
        self.openssl("req","-x509","-newkey","rsa:2048","-nodes","-keyout","ca.key",
                     "-out","ca.pem","-days","1","-subj","/CN=Disposable MathOS test CA",
                     "-addext","basicConstraints=critical,CA:TRUE")
        for name in ("central","worker"):
            self.openssl("req","-new","-newkey","rsa:2048","-nodes","-keyout",name+".key",
                         "-out",name+".csr","-subj","/CN="+name+".test")
            (self.root/(name+".ext")).write_text(
                "basicConstraints=critical,CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\n"
                "extendedKeyUsage=serverAuth,clientAuth\nsubjectAltName=DNS:"+name+".test\n")
            self.openssl("x509","-req","-in",name+".csr","-CA","ca.pem","-CAkey","ca.key",
                         "-CAcreateserial","-out",name+".pem","-days","1","-extfile",name+".ext")
            (self.root/(name+".key")).chmod(0o600)

    def pin(self,name):
        return hashlib.sha256(ssl.PEM_cert_to_DER_cert(
            (self.root/(name+".pem")).read_text())).hexdigest()

    def options(self,name):
        return dict(ca=self.root/"ca.pem",cert=self.root/(name+".pem"),key=self.root/(name+".key"))

    def transfer(self,source,destination,sender,receiver):
        digest=hashlib.sha256(source.read_bytes()).hexdigest()
        context=tls._context(**self.options(receiver),server=True)
        result=[]
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as listener:
            listener.bind(("127.0.0.1",0))
            listener.listen(1)
            port=listener.getsockname()[1]
            def serve():
                try:
                    result.append(tls._accept_one(listener,context=context,
                        peer_pin=bytes.fromhex(self.pin(sender)),destination=destination,
                        expected=bytes.fromhex(digest),deadline=time.monotonic()+10))
                except Exception as exc:
                    result.append(exc)
            thread=threading.Thread(target=serve,daemon=True)
            thread.start()
            try:
                sent=tls.send_file(address="127.0.0.1",port=port,
                    server_name=receiver+".test",**self.options(sender),
                    peer_pin=self.pin(receiver),source=source,expected_sha=digest)
            finally:
                thread.join(12)
            self.assertFalse(thread.is_alive())
            self.assertEqual(len(result),1)
            if isinstance(result[0],Exception):
                raise result[0]
            self.assertEqual(sent["sha256"],result[0]["sha256"])
            self.assertEqual(sent["tls"],"TLSv1.3")
            self.assertFalse(sent["central_proof_admitted"])
            self.assertEqual(destination.read_bytes(),source.read_bytes())
            self.assertEqual(destination.stat().st_mode & 0o777,0o600)

    def test_project_roundtrip_and_quarantine(self):
        request_file=self.root/"central-request.json"
        worker_request=self.root/"worker-request.json"
        worker_reply=self.root/"worker-response.json"
        central_reply=self.root/"central-response.json"
        # Real initialized project stores. Both have the same exact job ID;
        # registering the same label with same synthetic seed is a scope test.
        with project_workers.registry(self.review,self.config,"alpha") as (project,reg):
            worker,key=project_workers.credential(project,"fixture-worker",self.seed)
            reg.register(worker,key)
            request=project_workers.issue(reg,project,"fixture-worker",self.seed,self.job,actions=1)
            files.write(request_file,request)
            self.assertEqual(reg.agenda.status(self.job),"open")
        with project_workers.registry(self.review,self.config,"beta") as (project,reg):
            other,other_key=project_workers.credential(project,"fixture-worker",self.seed)
            self.assertNotEqual(other,worker)
            self.assertNotEqual(other_key,key)
            reg.register(other,other_key)
        self.transfer(request_file,worker_request,"central","worker")
        # Use the actual public supervisor CLI, not a mocked solver or a
        # direct call to managed_workers.respond. Whitelist child environment.
        env={k:os.environ[k] for k in ("PATH","HOME","LANG","LC_ALL","ELAN_HOME",
             "XDG_CACHE_HOME","XDG_DATA_HOME") if k in os.environ}
        env["MATHOS_WORKER_KEY"]=key.hex()
        completed=subprocess.run([sys.executable,"-m","mathos.research.worker_supervisor","run",
            "--mode","managed","--worker",worker,"--db",str(self.paths[2]),
            "--request",str(worker_request),"--output",str(worker_reply),
            "--approve-local-execution"],env=env,cwd=Path(__file__).resolve().parents[1],
            capture_output=True,text=True,timeout=150)
        self.assertEqual(completed.returncode,0)
        outcome=json.loads(completed.stdout)
        self.assertEqual(outcome["status"],"response_written")
        self.assertFalse(outcome["central_proof_admitted"])
        self.assertEqual(outcome["request_file_sha256"],hashlib.sha256(request_file.read_bytes()).hexdigest())
        self.assertNotIn(key.hex(),completed.stdout+completed.stderr)
        self.transfer(worker_reply,central_reply,"worker","central")
        received=files.read(central_reply)
        # Neither transport nor worker completion modified the authoritative root.
        with project_workers.registry(self.review,self.config,"beta") as (project,reg):
            with self.assertRaises(ValueError):
                project_workers.accept(reg,project,"fixture-worker",self.seed,request,received)
            self.assertEqual(reg.agenda.status(self.job),"open")
        with project_workers.registry(self.review,self.config,"alpha") as (project,reg):
            self.assertEqual(reg.agenda.status(self.job),"open")
            receipt=project_workers.accept(reg,project,"fixture-worker",self.seed,request,received)
            self.assertEqual(receipt["status"],"subgoal_checked")
            self.assertFalse(receipt["independent_review"])
            self.assertEqual(reg.agenda.status(self.job),"subgoal_checked")
            root=reg.db.execute("SELECT proof FROM acceleration_gap WHERE id=?",(self.job,)).fetchone()[0]
            self.assertIsNotNone(root)
            with self.assertRaises(ValueError):
                project_workers.accept(reg,project,"fixture-worker",self.seed,request,received)
            reg.agenda.memory.quarantine(root,"synthetic withdrawal")
            self.assertEqual(reg.agenda.status(self.job),"stale")
        with project_workers.registry(self.review,self.config,"beta") as (project,reg):
            self.assertEqual(reg.agenda.status(self.job),"open")


if __name__=="__main__":
    unittest.main()
