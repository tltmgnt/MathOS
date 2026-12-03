"""Paired development comparison of specialized routing, bucket CDCL, and hybrid."""
import hashlib,json,random,sys,time,os,signal,resource,multiprocessing as mp
from collections import Counter
from remetheon.research.pnp_v18_multifamily import solve as multi
from remetheon.research.pnp_bucket_cdcl import attempt as bucket
from remetheon.research.pnp_v18_general_fallback import solve as hybrid
from independent_pnp_v18_multifamily_probe import truth

STEPS=25000
SECONDS=1.25
WALL=3
MEMORY=512*1024*1024


def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def manifest(prior):
    rows=[{k:v for k,v in row.items() if k!='arms'}|{'phase13_archive_index':i} for i,row in enumerate(prior['rows'])]
    seen={(row['n'],tuple(sorted({tuple(sorted(set(q))) for q in row['clauses']}))) for row in rows}
    rng=random.Random(191303)
    for n in (8,10,12):
        counts=Counter()
        for _ in range(10000):
            if min(counts[False],counts[True])>=6:break
            f=set()
            while len(f)<4*n:
                w=rng.choice((2,3,3,4));q=tuple(sorted(x if rng.randrange(2) else -x for x in rng.sample(range(1,n+1),w)));f.add(q)
            f=sorted(f);key=(n,tuple(f))
            if key in seen:continue
            seen.add(key);sat=truth(n,f)
            if counts[sat]>=6:continue
            counts[sat]+=1
            rows.append({'n':n,'clauses':[list(q) for q in f],'kind':'fresh_mixed','reference':'sat' if sat else 'unsat','model':None,'reference_certificate':None})
        assert counts[False]==counts[True]==6
    assert len(rows)==386
    return rows


def worker(conn,arm,n,f,lib):
    try:
        resource.setrlimit(resource.RLIMIT_AS,(MEMORY,MEMORY));resource.setrlimit(resource.RLIMIT_CPU,(WALL,WALL))
        os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
        if arm=='multi':r=multi(n,f,lib,steps=STEPS,seconds=SECONDS)
        elif arm=='hybrid':r=hybrid(n,f,lib,steps=STEPS,seconds=SECONDS)
        else:
            t=bucket(n,f,STEPS,SECONDS)
            r={k:v for k,v in t.items() if k!='proof'}|{'certificate':t['proof']}
        conn.send(('result',r))
    except MemoryError:conn.send(('resource','memory'))
    except Exception as e:conn.send(('error',repr(e)))
    finally:conn.close()


def isolated(arm,n,f,lib):
    ctx=mp.get_context('fork');recv,send=ctx.Pipe(False);p=ctx.Process(target=worker,args=(send,arm,n,f,lib));start=time.monotonic();p.start();send.close()
    response=None
    try:
        if recv.poll(WALL):
            try:response=recv.recv()
            except EOFError:pass
    finally:
        recv.close()
        if response is None and p.is_alive():p.kill()
        p.join()
    wall=time.monotonic()-start
    if response is None:
        if p.exitcode not in (-signal.SIGKILL,-signal.SIGXCPU):raise RuntimeError(f'worker exit {p.exitcode}')
        r={'decision':'unknown','certificate':None,'work_steps':STEPS,'process_resource':'timeout_or_cpu_limit'}
    elif response[0]=='resource':r={'decision':'unknown','certificate':None,'work_steps':STEPS,'process_resource':response[1]}
    elif response[0]=='error':raise RuntimeError(response[1])
    else:
        if p.exitcode!=0:raise RuntimeError(f'worker exit {p.exitcode}')
        r=response[1]
    return {'result':r,'wall_seconds':wall}


def probe(prior):
    lib=prior['library'];cases=manifest(prior);rows=[];counts=Counter();strata={};routes=Counter();pairs=Counter()
    assert digest(cases)=='154ef69ad590c1da9d29e7d958ecf57f1c8e0f5df8c6a505f6e53c35a122307e'
    assert digest(lib)=='38183b12d698ccb6d4467b33a45dfc4620de6931d446b2ca69ace216848ffdf4'
    for i,row in enumerate(cases):
        n,f=row['n'],row['clauses'];arms={}
        names=['multi','bucket','hybrid'];names=names[i%3:]+names[:i%3]
        for arm in names:
            a=isolated(arm,n,f,lib);r=a['result'];d=r['decision'];assert d in ('unknown',row['reference']) and 0<=r['work_steps']<=STEPS
            arms[arm]=a
            for c in (counts,strata.setdefault(row['kind'],Counter())):
                c[arm+'_'+d]+=1;c[arm+'_work']+=r['work_steps']
                if 'process_resource' in r:c[arm+'_process_resource']+=1
            if d!='unknown' and arm!='bucket':routes[arm+'_'+r['attempts'][-1]['route']+'_'+d]+=1
        for arm in ('multi','bucket'):
            d=arms[arm]['result']['decision'];h=arms['hybrid']['result']['decision']
            if d=='unknown' and h!='unknown':pairs['gain_over_'+arm]+=1
            if d!='unknown' and h=='unknown':pairs['loss_vs_'+arm]+=1
        rows.append(dict(row,arms=arms))
    return {'library':lib,'manifest_sha256':digest(cases),'library_sha256':digest(lib),'rows':rows,'counts':dict(counts),'strata':{k:dict(v) for k,v in strata.items()},'routes':dict(routes),'pairs':dict(pairs),
            'envelope':{'work_steps':STEPS,'cooperative_seconds':SECONDS,'process_wall_seconds':WALL,'address_space_bytes':MEMORY,'cpu_cores':1},
            'scope':'archived regression and newly generated synthetic controls; not external blinded evaluation'}


if __name__=='__main__':
    prior=json.load(open(sys.argv[1]));print(json.dumps(manifest(prior) if '--manifest' in sys.argv else probe(prior),sort_keys=True))
