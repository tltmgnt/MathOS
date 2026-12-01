"""Actual SQLite monitor/catalog tests on synthetic schemas, not a service or kernel."""
from contextlib import closing, contextmanager
import itertools
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from apps.tect_x_faculty_review import operations as o, project_access as p

NOW = 1000
STATES = ('pending','running','finished','invalidated','expired','cancelled','abandoned','failed')

class MonitorAssurance(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.review=self.root/'review.sqlite'; self.alpha=self.root/'alpha.sqlite'
        self.beta=self.root/'beta.sqlite'; self.config=self.root/'catalog.json'
        with self.write(self.review) as db:
            db.executescript('CREATE TABLE users(id INTEGER,role TEXT); INSERT INTO users VALUES(1,\'admin\'); CREATE TABLE sessions(token_hash TEXT,user_id INTEGER); CREATE TABLE research_project_replay(id TEXT PRIMARY KEY,project_id TEXT NOT NULL,binding TEXT NOT NULL,state TEXT NOT NULL,expires_at INTEGER NOT NULL,started_at INTEGER);')
        for path in (self.alpha,self.beta):
            with self.write(path) as db:
                db.executescript('CREATE TABLE theorem_record(id TEXT,profile TEXT,goal_id TEXT,body TEXT); CREATE TABLE theorem_dependency(parent TEXT,child TEXT); CREATE TABLE theorem_quarantine(id TEXT,reason TEXT); CREATE TABLE acceleration_gap(id TEXT,proof TEXT);')
        self.config.write_text(json.dumps({'version':p.VERSION,'projects':[{'id':name,'generation':'1'*32,'database':str(path)} for name,path in [('alpha',self.alpha),('beta',self.beta)]]})); self.config.chmod(0o600)
        self.catalog=p.read_catalog(self.config,self.review)

    @contextmanager
    def write(self,path):
        with closing(sqlite3.connect(path)) as db,db:
            yield db
        path.chmod(0o600)

    def workers(self):
        with self.write(self.alpha) as db:
            db.executescript("CREATE TABLE managed_worker_generation(worker TEXT,epoch INTEGER,active INTEGER,PRIMARY KEY(worker,epoch)); CREATE TABLE managed_worker_lease(nonce TEXT PRIMARY KEY,worker TEXT,epoch INTEGER,job TEXT,state TEXT,expires INTEGER,actions INTEGER); INSERT INTO managed_worker_generation VALUES('private-worker',1,1),('retired-worker',1,0);")

    def snap(self):
        paths=(self.review,self.alpha,self.beta,self.config)
        before=[x.read_bytes() for x in paths]
        result=o.snapshot(self.review,self.config,now=NOW)
        self.assertEqual([x.read_bytes() for x in paths],before)
        self.assertFalse(result['fresh_kernel_replay']); self.assertFalse(result['worker_heartbeat_observed']); self.assertFalse(result['independent_review'])
        for secret in (str(self.root),'private-worker','retired-worker','secret-proof','secret-job','secret-reason'):
            self.assertNotIn(secret,json.dumps(result))
        return result

    def test_queue_boundary_oracle(self):
        bindings=[('alpha',self.catalog['alpha'].binding),('beta',self.catalog['beta'].binding),('alpha','old-binding'),('removed','old-binding')]
        rows=[(str(i),pid,b,state,expires,started) for i,(state,expires,started,(pid,b)) in enumerate(itertools.product(STATES,(NOW-1,NOW,NOW+1),(None,NOW-181,NOW-180,NOW-179,NOW+1),bindings))]
        with self.write(self.review) as db: db.executemany('INSERT INTO research_project_replay VALUES(?,?,?,?,?,?)',rows)
        r=self.snap(); q=r['replay_queue']
        self.assertEqual(q['stored_states'],{s:sum(x[3]==s for x in rows) for s in STATES})
        self.assertEqual(q['pending_unexpired'],sum(s=='pending' and e>NOW for _,_,_,s,e,_ in rows))
        self.assertEqual(q['pending_expired_not_reconciled'],sum(s=='pending' and e<=NOW for _,_,_,s,e,_ in rows))
        self.assertEqual(q['running_overdue'],sum(s=='running' and (a is None or a<=NOW-180) for _,_,_,s,_,a in rows))
        self.assertEqual(q['active_rows_outside_current_catalog'],sum(s in ('pending','running') and (pid,b) not in bindings[:2] for _,pid,b,s,_,_ in rows))
        self.assertEqual({a['code'] for a in r['alerts']},{'expired_pending','overdue_running','stale_catalog_queue_rows','replay_queue_ceiling_exceeded'})
        print('QUEUE',len(rows),'synthetic metadata rows; independent predicate counts agree')

    def test_lease_oracle(self):
        self.workers()
        rows=[(str(i),w,1,j,s,e,1) for i,(w,j,s,e) in enumerate(itertools.product(('private-worker','retired-worker','missing-worker'),('secret-job','job-b'),('issued','consumed','revoked','expired'),(NOW-1,NOW,NOW+1)))]
        with self.write(self.alpha) as db: db.executemany('INSERT INTO managed_worker_lease VALUES(?,?,?,?,?,?,?)',rows)
        r=self.snap(); w=r['projects'][0]['workers']; live=[x for x in rows if x[4]=='issued' and x[5]>NOW]
        self.assertEqual(w,{'active_generations':1,'issued_unexpired':len(live),'issued_expired_not_reconciled':sum(x[4]=='issued' and x[5]<=NOW for x in rows),'duplicate_live_jobs':sum(sum(x[3]==j for x in live)>1 for j in {x[3] for x in live}),'live_leases_without_active_generation':sum(x[1]!='private-worker' for x in live)})
        self.assertEqual({a['code'] for a in r['alerts']},{'expired_worker_leases','duplicate_live_job_leases','inactive_worker_generation_leases','worker_lease_ceiling_exceeded'})
        print('LEASE',len(rows),'synthetic metadata rows; independent predicate counts agree')

    def test_observed_is_not_health(self):
        self.workers()
        with self.write(self.alpha) as db:
            db.executemany('INSERT INTO managed_worker_lease VALUES(?,?,?,?,?,?,?)',[('n1','private-worker',1,'secret-job','issued',NOW+1,9),('n2','private-worker',1,'job-b','issued',NOW+1,1)])
            db.execute("INSERT INTO acceleration_gap VALUES('secret-job','secret-proof')")
            db.execute("INSERT INTO theorem_quarantine VALUES('secret-proof','secret-reason')")
        with self.write(self.review) as db: db.execute('INSERT INTO research_project_replay VALUES(?,?,?,?,?,?)',('future','alpha',self.catalog['alpha'].binding,'running',NOW+1,NOW+100))
        r=self.snap(); self.assertEqual(r['status'],'observed'); self.assertEqual(r['alerts'],[])
        self.assertEqual(r['projects'][0]['agenda']['jobs_with_stored_pointer'],1)
        self.assertEqual(r['projects'][0]['direct_quarantine_rows'],1)
        print('SCOPE: duplicate live worker, action 9, dangling/quarantined pointer, future start not alerted')

    def test_read_only_and_unavailable(self):
        with o.reader(self.alpha) as db:
            with self.assertRaises(sqlite3.OperationalError): db.execute("INSERT INTO theorem_quarantine VALUES('x','x')")
        with self.write(self.alpha) as db: db.execute('CREATE TABLE managed_worker_generation(worker TEXT)')
        r=self.snap(); self.assertEqual(r['projects'][0],{'project_id':'alpha','status':'unavailable'}); self.assertEqual(r['status'],'attention')
        with self.write(self.review) as db: db.execute("INSERT INTO research_project_replay VALUES('x','alpha','x','unknown',1000,NULL)")
        with self.assertRaises(ValueError): o.snapshot(self.review,self.config,now=NOW)
        with self.assertRaises(ValueError): o.snapshot(self.review,self.config,now=True)
        print('READ ONLY write rejected; partial schema, unknown state, invalid clock controlled')

    def test_real_wal_snapshot(self):
        with self.write(self.alpha) as db: db.execute('PRAGMA journal_mode=WAL')
        with o.reader(self.alpha) as reader:
            self.assertEqual(o.count(reader,'SELECT count(*) FROM theorem_quarantine'),0)
            with self.write(self.alpha) as writer: writer.execute("INSERT INTO theorem_quarantine VALUES('x','x')")
            self.assertEqual(o.count(reader,'SELECT count(*) FROM theorem_quarantine'),0)
        self.assertEqual(self.snap()['projects'][0]['direct_quarantine_rows'],1)
        print('WAL: old reader retains original snapshot; fresh observation sees revocation')

if __name__=='__main__': unittest.main()
