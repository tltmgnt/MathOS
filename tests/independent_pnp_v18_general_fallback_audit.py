"""Standalone evidence replay, including full-scan reverse unit propagation."""
import copy,hashlib,json,sys
from collections import Counter
from itertools import product
from independent_pnp_v18_multifamily_audit import audit as prior_audit, portfolio, hall_report, model, unit, dual

STEPS=25000


def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def rup(n,f,additions):
    assert isinstance(additions,list) and 1<=len(additions)<=4096 and additions[-1]==[]
    db=[set(q) for q in f if not any(-x in q for x in q)]
    for q in additions:
        assert isinstance(q,list) and q==sorted(set(q)) and all(type(x) is int and 0<abs(x)<=n and -x not in q for x in q)
        known={-x for x in q};conflict=False
        while not conflict:
            before=len(known)
            for c in db:
                if c&known:continue
                free={x for x in c if -x not in known}
                if not free:conflict=True;break
                if len(free)==1:known.update(free)
            if len(known)==before:break
        assert conflict,'not a RUP addition'
        db.append(set(q))
    return len(additions)


def bucket(n,f,r,q):
    d,c=r['decision'],r['certificate'];w,s,v=(r[k] for k in ('work_steps','search_steps','replay_steps'))
    assert all(type(x) is int and 0<=x<=q for x in (w,s,v)) and s+v==w
    if d=='unknown':
        assert c is None and r['status'] in ('search_exhausted','replay_exhausted')
        if r['status']=='search_exhausted':assert v==0
        return 0
    assert d in ('sat','unsat') and r['status']=='replayed' and c['decision']==d
    if d=='sat':model(n,f,c['certificate']);return 0
    return rup(n,f,c['certificate'])


def hybrid(n,f,lib,r):
    routes=['quick','gate','hall','propagation','affine','bucket'];a=r['attempts'];used=0;d='unknown';c=None;adds=0
    assert len(a)<=len(routes)
    for i,x in enumerate(a):
        route=x['route'];t=x['report'];left=STEPS-used
        assert i<len(routes) and route==routes[i] and d=='unknown' and left>=5
        q=min(left,STEPS//10) if route in ('quick','gate') else max(1,left//4) if route in ('propagation','affine') else left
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
            if not t['eligible']:routes.remove('hall')
        elif route=='hall':hall_report(n,f,lib,t,q)
        elif route=='bucket':adds+=bucket(n,f,t,q)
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


def audit(report,prior,shared,library_report,rectangular):
    pa=prior_audit(prior,shared,library_report,rectangular)
    lib=report['library'];assert lib==prior['library'] and len(report['rows'])==386
    assert digest(lib)==report['library_sha256']=='38183b12d698ccb6d4467b33a45dfc4620de6931d446b2ca69ace216848ffdf4'
    cases=[{k:v for k,v in row.items() if k!='arms'} for row in report['rows']]
    assert digest(cases)==report['manifest_sha256']=='154ef69ad590c1da9d29e7d958ecf57f1c8e0f5df8c6a505f6e53c35a122307e'
    assert report['envelope']=={'work_steps':STEPS,'cooperative_seconds':1.25,'process_wall_seconds':3,'address_space_bytes':512*1024*1024,'cpu_cores':1}
    counts=Counter();strata={};routes=Counter();pairs=Counter();positive=Counter();adds=Counter();fresh=Counter();seen=set()
    for i,row in enumerate(report['rows']):
        n,f,ref,kind=row['n'],row['clauses'],row['reference'],row['kind'];key=(n,tuple(sorted({tuple(sorted(set(q))) for q in f})))
        assert all(type(x) is int and 0<abs(x)<=n for q in f for x in q)
        if i<350:assert cases[i]==({k:v for k,v in prior['rows'][i].items() if k!='arms'}|{'phase13_archive_index':i})
        else:
            assert kind=='fresh_mixed' and n in (8,10,12) and key not in seen
            sat=any(all(any(a[abs(x)-1]==(x>0) for x in q) for q in f) for a in product((False,True),repeat=n))
            assert ref==('sat' if sat else 'unsat');fresh[str(n)+'_'+ref]+=1
        seen.add(key)
        assert set(row['arms'])=={'multi','bucket','hybrid'}
        for arm,a in row['arms'].items():
            r=a['result'];d=r['decision'];w=r['work_steps'];assert d in ('unknown',ref) and type(w) is int and 0<=w<=STEPS
            if 'process_resource' in r:assert d=='unknown' and r['certificate'] is None and w==STEPS
            elif arm=='multi':portfolio(n,f,lib,r,True)
            elif arm=='bucket':adds[arm]+=bucket(n,f,r,STEPS)
            else:adds[arm]+=hybrid(n,f,lib,r)
            for c in (counts,strata.setdefault(kind,Counter())):
                c[arm+'_'+d]+=1;c[arm+'_work']+=w
                if 'process_resource' in r:c[arm+'_process_resource']+=1
            if d!='unknown':
                positive[arm]+=1
                if arm!='bucket':routes[arm+'_'+r['attempts'][-1]['route']+'_'+d]+=1
        for arm in ('multi','bucket'):
            d=row['arms'][arm]['result']['decision'];h=row['arms']['hybrid']['result']['decision']
            if d=='unknown' and h!='unknown':pairs['gain_over_'+arm]+=1
            if d!='unknown' and h=='unknown':pairs['loss_vs_'+arm]+=1
    assert all(fresh[str(n)+'_'+d]==6 for n in (8,10,12) for d in ('sat','unsat'))
    assert dict(counts)==report['counts'] and {k:dict(v) for k,v in strata.items()}==report['strata'] and dict(routes)==report['routes'] and dict(pairs)==report['pairs']
    return {'rows':386,'arm_reports':1158,'positive_certificates':dict(positive),'rup_additions':dict(adds),'fresh_reference_labels':dict(fresh),'counts':dict(counts),'strata':report['strata'],'routes':dict(routes),'pairs':dict(pairs),'prior_positive_certificates':pa['positive_certificates'],'scope':'independent mathematical replay and budget arithmetic; not timing or negative-search authentication'}


def tamper(report):
    lib=report['library'];count=0
    row=next(x for x in report['rows'] if x['arms']['hybrid']['result']['decision']=='unsat' and x['arms']['hybrid']['result']['attempts'][-1]['route']=='bucket')
    r=copy.deepcopy(row['arms']['hybrid']['result']);r['attempts'][-1]['report']['certificate']['certificate'].pop()
    sat=next(x for x in report['rows'] if x['arms']['bucket']['result']['decision']=='sat')
    bad=copy.deepcopy(sat['arms']['bucket']['result']);bad['certificate']['certificate'][0]=None
    g=copy.deepcopy(row['arms']['hybrid']['result']);a=next(x for x in g['attempts'] if x['route']=='gate');a['report']['eligible']=not a['report']['eligible']
    w=copy.deepcopy(row['arms']['hybrid']['result']);w['attempts'][-1]['quota']+=1
    for fn in (lambda:hybrid(row['n'],row['clauses'],lib,r),lambda:bucket(sat['n'],sat['clauses'],bad,STEPS),lambda:hybrid(row['n'],row['clauses'],lib,g),lambda:hybrid(row['n'],row['clauses'],lib,w),lambda:rup(1,[[1]],[[]])):
        try:fn()
        except (AssertionError,ValueError):count+=1
        else:raise AssertionError('corruption accepted')
    return count


if __name__=='__main__':
    data=[json.load(open(x)) for x in sys.argv[1:]];r=audit(*data);r['tamper_rejected']=tamper(data[0]);print(json.dumps(r,sort_keys=True,indent=2))
