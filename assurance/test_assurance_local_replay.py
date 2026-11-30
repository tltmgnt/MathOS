"""Exact local-replay wrapper controls; deliberately no simulated kernel proof.

Receipt tests substitute worker output at the subprocess boundary to test
parent validation, not to claim a bypass of trusted local execution.
"""
import copy
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from mathos.research import local_replay as lr

RID = '1' * 64
GOAL = '2' * 64
DEP = '3' * 64


@unittest.skipUnless(os.name == 'posix', 'POSIX controls')
class ReplayBoundary(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / 'test.sqlite'
        with closing(sqlite3.connect(self.db)) as con, con:
            con.execute('PRAGMA journal_mode=WAL')
            con.execute('CREATE TABLE theorem_record(id TEXT PRIMARY KEY, profile TEXT, goal_id TEXT)')
            con.execute('CREATE TABLE theorem_quarantine(id TEXT PRIMARY KEY, reason TEXT)')
            con.execute('INSERT INTO theorem_record VALUES(?,?,?)', (RID,lr.INIT_PROFILE,GOAL))
        self.request = lr.make_request(self.db, RID)
        self.path = Path(self.tmp.name) / 'request.json'
        self.path.write_text(json.dumps(self.request))

    def test_request_contract_and_read_only(self):
        self.assertEqual(lr.validate_request(self.request)['goal_id'], GOAL)
        self.assertIsNone(lr.make_request(self.db, DEP))
        for field,value in [('wall_seconds',121),('max_edges',True),('max_records',32.0)]:
            q = copy.deepcopy(self.request)
            q['body']['budget'][field] = value
            q['request_id'] = lr._digest(q['body'])
            with self.assertRaises(ValueError): lr.validate_request(q)
        q=copy.deepcopy(self.request); q['request_id']='0'*64
        with self.assertRaises(ValueError): lr.validate_request(q)
        self.path.write_bytes(b' '*(lr.MAX_REQUEST_BYTES+1))
        with self.assertRaises(ValueError): lr._read_request(self.path)
        con = lr._connect(self.db)
        try:
            with self.assertRaises(sqlite3.OperationalError):
                con.execute('DELETE FROM theorem_record')
        finally: con.close()
        self.assertEqual(lr.make_request(self.db,RID),self.request)
        print('REQUEST: 5 malformed controls rejected; real SQLite read-only write rejected')

    def test_snapshot_consistency_not_perpetual_freshness(self):
        reader=lr._connect(self.db)
        try:
            self.assertIsNone(reader.execute('SELECT reason FROM theorem_quarantine WHERE id=?',(RID,)).fetchone())
            with closing(sqlite3.connect(self.db)) as writer, writer:
                writer.execute('INSERT INTO theorem_quarantine VALUES(?,?)',(RID,'withdrawn'))
            self.assertIsNone(reader.execute('SELECT reason FROM theorem_quarantine WHERE id=?',(RID,)).fetchone())
        finally: reader.close()
        fresh=lr._connect(self.db)
        try:
            self.assertEqual(fresh.execute('SELECT reason FROM theorem_quarantine WHERE id=?',(RID,)).fetchone(),('withdrawn',))
        finally: fresh.close()
        print('SNAPSHOT: committed revocation invisible to old snapshot, visible to fresh snapshot')

    def worker_output(self, receipt=None, raw=None):
        if raw is None: raw=json.dumps(receipt).encode()
        def spawn(*args,**kwargs):
            kwargs['stdout'].write(raw)
            kwargs['stdout'].flush()
            class Finished:
                pid=12345
                returncode=0
                def wait(self,timeout=None): return 0
            return Finished()
        with patch.object(lr.subprocess,'Popen',side_effect=spawn),patch.object(lr.os,'killpg'):
            return lr.run_bounded(self.path,self.db)['body']['status']

    def test_supervisor_receipt_controls_and_trust_scope(self):
        root={'record_id':RID,'evidence':{'id':GOAL,'profile':lr.INIT_PROFILE}}
        good=lr._receipt(self.request,'kernel_checked',[root])
        # Expected: trusted worker output needs a matching root, not signature.
        self.assertEqual(self.worker_output(good),'kernel_checked')
        for raw in (b'not JSON',b' '* (lr.MAX_REPORT_BYTES+1)):
            self.assertEqual(self.worker_output(raw=raw),'worker_failed')
        for field,value in [('record_id',DEP),('request_id','0'*64),('fresh_kernel_replay',False),
                            ('independent_review',True),('checked_records',[])]:
            q=copy.deepcopy(good);q['body'][field]=value;q['receipt_id']=lr._digest(q['body'])
            self.assertEqual(self.worker_output(q),'worker_failed')
        # Deliberate malformed trusted-worker simulations, not real replay.
        # Document the exact checks absent at the supervisor boundary.
        for field,value in [('semantic_review','approved'),('scope','external attestation'),
                            ('checked_records',[root,root]),('checked_records',[root,{'unrelated':True}])]:
            q=copy.deepcopy(good);q['body'][field]=value;q['receipt_id']=lr._digest(q['body'])
            self.assertEqual(self.worker_output(q),'kernel_checked')
        print('RECEIPT: 7 negative controls rejected; 4 malformed trusted-worker outputs accepted')

    def test_real_process_group_timeout(self):
        original=subprocess.Popen
        spawned=[]
        def spawn(cmd,**kwargs):
            # Harmless actual local process instead of replay worker.
            p=original([sys.executable,'-c','import time; time.sleep(10)'],**kwargs)
            spawned.append(p)
            return p
        with patch.dict(lr.BUDGET,{'wall_seconds':1}):
            self.path.write_text(json.dumps(lr.make_request(self.db,RID)))
            with patch.object(lr.subprocess,'Popen',side_effect=spawn):
                result=lr.run_bounded(self.path,self.db)['body']
        self.assertEqual(result['status'],'budget_exhausted')
        self.assertFalse(result['fresh_kernel_replay'])
        self.assertEqual(result['checked_records'],[])
        self.assertEqual(spawned[0].poll(),-9)
        print('TIMEOUT: real harmless process killed and no positive receipt')


if __name__=='__main__': unittest.main()
