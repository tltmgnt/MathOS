"""Project-bound managed envelopes; simulated kernel fixture, no proof claim."""
import json
import sys
from pathlib import Path
from unittest.mock import patch
import pytest
from test_project_access import stores

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import project_workers as pw

SEED=bytes(range(32))
NEW=bytes(range(1,33))
TRUE={"nodes":[{"op":"const","name":"True"}],"root":0}


def init_agenda(paths):
    from remetheon.memory.theorem_memory import TheoremMemory
    from mathos.research.research_acceleration import GapAgenda
    jobs=[]
    for path in paths:
        m=TheoremMemory(path)
        a=GapAgenda(m)
        jobs.append(a.submit("Navier-Stokes","weak_compactness",TRUE))
        m.close()
    return jobs


def test_identical_job_different_project_and_revocation(stores):
    from mathos.research import managed_workers as managed
    from remetheon.memory.theorem_memory import TheoremMemory
    from remetheon.memory.universal_ir import obligation
    from mathos.research.research_acceleration import worker_packet
    review,config,body,paths,ids,users=stores
    jobs=init_agenda(paths)
    assert jobs[0]==jobs[1]
    with pw.registry(review,config,"alpha") as (alpha,ra), pw.registry(review,config,"beta") as (beta,rb):
        wa,ka=pw.credential(alpha,"worker-a",SEED)
        wb,kb=pw.credential(beta,"worker-a",SEED)
        assert wa!=wb and ka!=kb and ka!=SEED
        with pytest.raises(ValueError):
            pw.issue(rb,alpha,'worker-a',SEED,jobs[0],actions=1,now=100)
        ra.register(wa,ka)
        rb.register(wb,kb)
        request=pw.issue(ra,alpha,"worker-a",SEED,jobs[0],actions=2,now=100)
        with pytest.raises(ValueError):
            managed._request(request,wb,kb,101)
        with pytest.raises(ValueError):
            pw.issue(ra,alpha,"worker-a",SEED,jobs[0],actions=1,now=101)
        worker=TheoremMemory(":memory:")
        try:
            with patch("remetheon.memory.general_theorem.check",side_effect=lambda g,**kw:
                       {**obligation(g),"status":"kernel_checked"}):
                rid=worker.admit(TRUE,{"kind":"term","term":{"nodes":[{"op":"const","name":"True.intro"}],"root":0}})
                packet=worker_packet(worker,request["body"]["exchange"]["body"]["request"],rid)
                with patch("mathos.research.authenticated_exchange.solve_request",return_value=packet):
                    reply=managed.respond(worker,request,wa,ka,now=101)
                with pytest.raises(ValueError):
                    pw.accept(rb,beta,"worker-a",SEED,request,reply,now=102)
                assert rb.db.execute("SELECT proof FROM acceleration_gap WHERE id=?",(jobs[1],)).fetchone()[0] is None
                with patch.object(ra.agenda,"accept",side_effect=ValueError("fixture rejection")) as verify:
                    with pytest.raises(ValueError):
                        pw.accept(ra,alpha,"worker-a",SEED,request,reply,now=102)
                    assert verify.call_count==1
                with pytest.raises(ValueError):
                    pw.accept(ra,alpha,"worker-a",SEED,request,reply,now=103)
                fresh=pw.issue(ra,alpha,"worker-a",SEED,jobs[0],actions=1,now=104)
                ra.rotate(wa,pw.credential(alpha,"worker-a",NEW)[1])
                with pytest.raises(ValueError):
                    pw.accept(ra,alpha,"worker-a",SEED,fresh,reply,now=105)
                ra.revoke(wa)
                with pytest.raises(ValueError):
                    pw.issue(ra,alpha,"worker-a",NEW,jobs[0],actions=1,now=106)
        finally:
            worker.close()


def test_caps_and_generation_binding(stores,monkeypatch):
    review,config,body,paths,ids,users=stores
    jobs=init_agenda(paths)
    with pw.registry(review,config,"alpha") as (alpha,r):
        worker,key=pw.credential(alpha,"one",SEED)
        r.register(worker,key)
        with pytest.raises(ValueError):
            pw.issue(r,alpha,"one",SEED,jobs[0],actions=9,now=100)
        with pytest.raises(ValueError):
            pw.issue(r,alpha,"one",SEED,jobs[0],actions=1,lifetime=301,now=100)
        req=pw.issue(r,alpha,"one",SEED,jobs[0],actions=1,lifetime=10,now=100)
        second=r.agenda.submit("Yang-Mills","weak_compactness",TRUE)
        w2,k2=pw.credential(alpha,"two",NEW)
        r.register(w2,k2)
        with monkeypatch.context() as mp:
            mp.setattr(pw,"MAX_ACTIVE",1)
            with pytest.raises(ValueError):
                pw.issue(r,alpha,"two",NEW,second,actions=1,now=101)
            pw.issue(r,alpha,"two",NEW,second,actions=1,now=110)
    body["projects"][0]["generation"]="7"*32
    config.write_text(json.dumps(body))
    with pw.registry(review,config,"alpha") as (new,r):
        nw,nk=pw.credential(new,"one",SEED)
        assert nw!=worker and nk!=key
        with pytest.raises(ValueError):
            pw.issue(r,new,"one",SEED,jobs[0],actions=1,now=111)
        from mathos.research import managed_workers
        with pytest.raises(ValueError):
            managed_workers._request(req,nw,nk,105)


def test_cli_approval_and_private_credentials(stores,monkeypatch,capsys):
    review,config,body,paths,ids,users=stores
    init_agenda(paths)
    args=["--review-db",str(review),"--project-config",str(config),
          "--project","alpha","--worker","one"]
    with pytest.raises(SystemExit):
        pw.main(["register",*args])
    monkeypatch.setenv("MATHOS_PROJECT_WORKER_SEED",SEED.hex())
    assert pw.main(["register",*args,"--approve-local-operation"])==0
    public=paths[0].parent/'public'
    public.mkdir(mode=0o755)
    public.chmod(0o755)
    monkeypatch.setenv('MATHOS_PROJECT_WORKER_SEED',SEED.hex())
    assert pw.main(['credential',*args,'--output',str(public/'bad.json'),'--approve-local-operation'])==1
    assert not (public/'bad.json').exists()
    out=paths[0].parent/"credential.json"
    monkeypatch.setenv("MATHOS_PROJECT_WORKER_SEED",SEED.hex())
    assert pw.main(["credential",*args,"--output",str(out),"--approve-local-operation"])==0
    data=json.loads(out.read_text())
    assert data["project_id"]=="alpha" and data["key"]!=SEED.hex()
    assert out.stat().st_mode & 0o777==0o600
    stdout=capsys.readouterr().out
    assert data["key"] not in stdout and SEED.hex() not in stdout
    with pytest.raises(SystemExit):
        pw.main(["credential",*args,"--output",str(out),"--approve-local-operation"])
