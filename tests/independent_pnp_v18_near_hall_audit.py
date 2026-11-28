"""Independent model, RUP, reference and quota replay for near-Hall portfolio."""
import json,sys,copy
from collections import Counter
from itertools import product
from independent_pnp_v18_general_fallback_audit import audit as prior_audit, hybrid, bucket, hall_report, model, unit, dual

STEPS=25000


def near(n,f,r,q):
    d,c,w=r['decision'],r['certificate'],r['work_steps']
    assert type(w) is int and 0<=w<=q
    if d=='sat':assert r['status']=='verified' and c['decision']=='sat';model(n,f,c['model'])
    else:
        assert d=='unknown' and c is None and r['status'] in ('not_found','resource_exhausted')
        if r['status']=='resource_exhausted':assert w==q


def candidate(n,f,lib,r):
    routes=['quick','gate','hall','near','propagation','affine','bucket'];a=r['attempts'];used=0;d='unknown';c=None;adds=0
    assert len(a)<=len(routes)
    for i,x in enumerate(a):
        route=x['route'];t=x['report'];left=STEPS-used
        assert i<len(routes) and route==routes[i] and d=='unknown' and left>=5
        q=min(left,STEPS//10) if route in ('quick','gate') else max(1,left*4//5) if route=='near' else max(1,left//4) if route in ('propagation','affine') else left
        assert x['quota']==q and type(t['work_steps']) is int and 0<=t['work_steps']<=q
        d,c=t['decision'],t['certificate'];assert d in ('sat','unsat','unknown')
        if route=='gate':
            assert d=='unknown' and c is None and type(t['eligible']) is bool
            if t['status']=='resource_exhausted':assert t['eligible'] and t['work_steps']==q
            else:
                assert t['status']=='screened' and t['work_steps']==len(f)+len(lib)
                widths=Counter(map(len,f));possible=False
                for rec in lib:
                    g,b=len(rec['certificate']['groups']),len(rec['certificate']['buckets'])
                    if 1<=b<g and widths[b]>=g and widths[2]>=b*g*(g-1)//2:possible=True
                assert possible==t['eligible']
            if not t['eligible']:routes.remove('hall');routes.remove('near')
        elif route=='hall':hall_report(n,f,lib,t,q)
        elif route=='bucket':adds+=bucket(n,f,t,q)
        elif route=='near':near(n,f,t,q)
        elif route=='affine':
            if d=='unknown':assert c is None and t['status'] in ('resource_exhausted','unrecognized')
            else:
                assert c['decision']==d and t['status']=='replayed'
                if d=='sat':model(n,f,c['certificate'])
                else:dual(n,f,c['certificate'])
        else:
            if d=='unknown':
                assert c is None and t['status'] in ('not_found','resource_exhausted')
                if t['status']=='resource_exhausted':assert t['work_steps']==q
            else:
                assert t['status']=='verified' and c['decision']==d
                if d=='sat':assert route=='propagation';model(n,f,c['model'])
                else:unit(n,f,c['trace'])
        used+=t['work_steps']
    assert (used,d,c)==(r['work_steps'],r['decision'],r['certificate'])
    return adds


def audit(report,prior,multi,shared,library,rectangular):
    pa=prior_audit(prior,multi,shared,library,rectangular)
    lib=report['library'];assert lib==prior['library'] and report['manifest_sha256']==prior['manifest_sha256'] and report['envelope']==prior['envelope']
    assert len(report['rows'])==len(prior['rows'])==386
    counts=Counter();strata={};routes=Counter();pairs=Counter();positive=Counter();adds=Counter();controls=Counter()
    for row,old in zip(report['rows'],prior['rows']):
        assert {k:v for k,v in row.items() if k!='arms'}=={k:v for k,v in old.items() if k!='arms'}
        n,f,ref,kind=row['n'],row['clauses'],row['reference'],row['kind']
        assert set(row['arms'])=={'baseline','candidate'}
        for arm,a in row['arms'].items():
            r=a['result'];d=r['decision'];w=r['work_steps'];assert d in ('unknown',ref) and type(w) is int and 0<=w<=STEPS
            if 'process_resource' in r:assert d=='unknown' and r['certificate'] is None and w==STEPS
            else:adds[arm]+=(hybrid if arm=='baseline' else candidate)(n,f,lib,r)
            for c in (counts,strata.setdefault(kind,Counter())):
                c[arm+'_'+d]+=1;c[arm+'_work']+=w
                if 'process_resource' in r:c[arm+'_process_resource']+=1
            if d!='unknown':positive[arm]+=1;routes[arm+'_'+r['attempts'][-1]['route']+'_'+d]+=1
        a,b=(row['arms'][k]['result']['decision'] for k in ('baseline','candidate'))
        if a=='unknown' and b!='unknown':pairs['gain']+=1
        if a!='unknown' and b=='unknown':pairs['loss']+=1
    assert dict(counts)==report['counts'] and {k:dict(v) for k,v in strata.items()}==report['strata'] and dict(routes)==report['routes'] and dict(pairs)==report['pairs']
    assert len(report['controls'])==1000
    for i,row in enumerate(report['controls']):
        n,f,r,kind=row['n'],row['clauses'],row['result'],row['kind'];assert kind==('recognized' if i<600 else 'perturbed') and 1<=n<=12
        assert all(type(x) is int and 0<abs(x)<=n for q in f for x in q)
        sat=any(all(any(a[abs(x)-1]==(x>0) for x in q) for q in f) for a in product((False,True),repeat=n))
        ref='sat' if sat else 'unsat';assert row['reference']==ref
        near(n,f,r,STEPS);assert r['decision']=='unknown' or sat
        if i<600:assert (r['decision']=='sat')==sat and r['status']!='resource_exhausted'
        controls[kind+'_'+ref+'_'+r['decision']]+=1
    return {'rows':386,'arm_reports':772,'positive_certificates':dict(positive),'rup_additions':dict(adds),'controls':dict(controls),'counts':dict(counts),'strata':report['strata'],'routes':dict(routes),'pairs':dict(pairs),'prior_positive_certificates':pa['positive_certificates'],'scope':'independent certificate and reference replay; not timing authentication'}


def tamper(report):
    lib=report['library'];row=next(x for x in report['rows'] if x['arms']['candidate']['result']['decision']=='sat' and x['arms']['candidate']['result']['attempts'][-1]['route']=='near')
    r=copy.deepcopy(row['arms']['candidate']['result']);r['attempts'][-1]['report']['certificate']['model'][0]=None
    q=copy.deepcopy(row['arms']['candidate']['result']);q['attempts'][-1]['quota']+=1
    bad={'decision':'sat','status':'verified','work_steps':10,'certificate':{'decision':'sat','model':[False]}}
    count=0
    for fn in (lambda:candidate(row['n'],row['clauses'],lib,r),lambda:candidate(row['n'],row['clauses'],lib,q),lambda:near(1,[[1]],bad,STEPS)):
        try:fn()
        except (AssertionError,ValueError):count+=1
        else:raise AssertionError('tamper accepted')
    return count


if __name__=='__main__':
    data=[json.load(open(x)) for x in sys.argv[1:]];r=audit(*data);r['tamper_rejected']=tamper(data[0]);print(json.dumps(r,sort_keys=True,indent=2))
