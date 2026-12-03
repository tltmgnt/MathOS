"""Paired archived regression and new small exact-oracle controls."""
import json,sys,random,time,os,resource,signal,multiprocessing as mp
from collections import Counter
from itertools import combinations
from remetheon.research.pnp_v18_near_hall_portfolio import solve as candidate
from remetheon.research.pnp_v18_general_fallback import solve as baseline
from remetheon.research.pnp_near_hall_model import solve as near
from independent_pnp_v18_multifamily_probe import truth

STEPS=25000
SECONDS=1.25
WALL=3
MEMORY=512*1024*1024


def worker(conn,arm,n,f,lib):
    try:
        resource.setrlimit(resource.RLIMIT_AS,(MEMORY,MEMORY));resource.setrlimit(resource.RLIMIT_CPU,(WALL,WALL))
        os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
        r=(candidate if arm=='candidate' else baseline)(n,f,lib,steps=STEPS,seconds=SECONDS)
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


def controls():
    rng=random.Random(192409);rows=[]
    for i in range(1000):
        g=rng.randint(2,4);n=3*g
        groups=[list(range(3*j+1,3*j+4)) for j in range(g)]
        labels=[rng.randrange(rng.randint(2,5)) for _ in range(n)]
        binary=[[-x,-y] for x,y in combinations(range(1,n+1),2) if labels[x-1]==labels[y-1]]
        if binary and i%2:binary.pop(rng.randrange(len(binary)))
        f=groups+binary
        if i>=600:
            for _ in range(rng.randint(1,4)):
                if f and rng.randrange(2):f.pop(rng.randrange(len(f)))
                else:f.append([x if rng.randrange(2) else -x for x in rng.sample(range(1,n+1),rng.randrange(5))])
        p=list(range(1,n+1));rng.shuffle(p);p=[x if rng.randrange(2) else -x for x in p]
        f=[[p[abs(x)-1]*(1 if x>0 else -1) for x in q] for q in f];rng.shuffle(f)
        ref='sat' if truth(n,f) else 'unsat';a=near(n,f)
        assert a['decision'] in ('unknown','sat') and (a['decision']!='sat' or ref=='sat')
        if i<600:assert (a['decision']=='sat')==(ref=='sat') and a['status']!='resource_exhausted'
        rows.append({'n':n,'clauses':f,'reference':ref,'kind':'recognized' if i<600 else 'perturbed','result':a})
    first=next(x for x in rows if x['result']['decision']=='sat');n,f=first['n'],first['clauses'];w=first['result']['work_steps']
    for q in (1,w-1,w):
        t=near(n,f,steps=q);assert t['decision']==('sat' if q==w else 'unknown') and t['work_steps']<=q
    return rows,w


def probe(prior):
    lib=prior['library'];rows=[];counts=Counter();strata={};routes=Counter();pairs=Counter()
    for i,row in enumerate(prior['rows']):
        n,f=row['n'],row['clauses'];arms={}
        names=('baseline','candidate') if i%2==0 else ('candidate','baseline')
        for arm in names:
            a=isolated(arm,n,f,lib);r=a['result'];d=r['decision'];assert d in ('unknown',row['reference']) and 0<=r['work_steps']<=STEPS
            arms[arm]=a
            for c in (counts,strata.setdefault(row['kind'],Counter())):
                c[arm+'_'+d]+=1;c[arm+'_work']+=r['work_steps']
                if 'process_resource' in r:c[arm+'_process_resource']+=1
            if d!='unknown':routes[arm+'_'+r['attempts'][-1]['route']+'_'+d]+=1
        a,b=(arms[k]['result']['decision'] for k in ('baseline','candidate'))
        if a=='unknown' and b!='unknown':pairs['gain']+=1
        if a!='unknown' and b=='unknown':pairs['loss']+=1
        rows.append({k:v for k,v in row.items() if k!='arms'}|{'arms':arms})
    extra,w=controls()
    return {'library':lib,'manifest_sha256':prior['manifest_sha256'],'rows':rows,'controls':extra,'boundary_work':w,'counts':dict(counts),'strata':{k:dict(v) for k,v in strata.items()},'routes':dict(routes),'pairs':dict(pairs),'envelope':prior['envelope'],'scope':'archived regression and new synthetic small oracle controls; no external holdout'}

if __name__=='__main__':print(json.dumps(probe(json.load(open(sys.argv[1]))),sort_keys=True))
