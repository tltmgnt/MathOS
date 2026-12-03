"""Experimental certificate portfolio: cheap screening, specialized probes, then bucket CDCL."""
import time
from collections import Counter
from remetheon.research.pnp_bounded_matching import Meter, Limit
from remetheon.research.pnp_v18_multifamily import quick, propagation, _attempt
from remetheon.research.pnp_hall_shared_index import solve as hall
from remetheon.research.pnp_xor_subsystem import attempt as affine
from remetheon.research.pnp_bucket_cdcl import attempt as bucket
from remetheon.research.pnp_near_hall_model import solve as near


def gate(f,records,b):
    # Raw width histogram is a routing heuristic, not a semantic classifier.
    # Duplicates or redundant literals can affect the result; never credits proof.
    widths=Counter()
    for q in f:
        b.tick();widths[len(q)]+=1
    possible=False
    for rec in records:
        b.tick();c=rec['certificate'];r,s=len(c['groups']),len(c['buckets'])
        if 1<=s<r and widths[s]>=r and widths[2]>=s*r*(r-1)//2:possible=True
    return possible


def solve(n,f,records,*,steps=25000,seconds=1.25):
    Meter(steps,seconds)
    if type(steps) is not int or steps<20 or not isinstance(records,(list,tuple)) or len(records)>32:
        raise ValueError('portfolio envelope')
    deadline=time.monotonic()+seconds;used=0;attempts=[];decision='unknown';cert=None
    screened=True
    for route in ('quick','gate','hall','near','propagation','affine','bucket'):
        if route in ('hall','near') and not screened:continue
        left=deadline-time.monotonic();remaining=steps-used
        if remaining<5 or left<=0:break
        q=min(remaining,max(1,steps//10)) if route in ('quick','gate') else max(1,remaining*4//5) if route=='near' else max(1,remaining//4) if route in ('propagation','affine') else remaining
        t=left*q/remaining
        if route=='gate':
            b=Meter(q,t)
            try:
                screened=gate(f,records,b);w=b.used;status='screened'
            except Limit:
                screened=True;w=q;status='resource_exhausted'
            r={'decision':'unknown','certificate':None,'work_steps':w,'status':status,'eligible':screened}
        elif route=='hall':r=hall(n,f,records,steps=q,seconds=t)
        elif route=='near':r=near(n,f,steps=q,seconds=t)
        elif route in ('affine','bucket'):
            raw=(affine if route=='affine' else bucket)(n,f,q,t)
            r={'decision':raw['decision'],'certificate':raw['proof'],'status':raw['status'],'work_steps':raw['work_steps']}
            if route=='bucket':r.update(search_steps=raw['search_steps'],replay_steps=raw['replay_steps'])
        else:r=_attempt(quick if route=='quick' else propagation,n,f,q,t)
        if type(r['work_steps']) is not int or not 0<=r['work_steps']<=q:raise ValueError('route budget')
        attempts.append({'route':route,'quota':q,'report':r});used+=r['work_steps']
        if r['decision']!='unknown':decision=r['decision'];cert=r['certificate'];break
    return {'decision':decision,'certificate':cert,'work_steps':used,'attempts':attempts}
