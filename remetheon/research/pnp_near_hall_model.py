"""SAT-only model construction for disjoint choice groups with near-clique conflicts."""
from collections import deque
from itertools import combinations
from remetheon.research.pnp_bounded_matching import normalize, order, check, Meter, Limit


def propose(n,f,b):
    known=normalize(n,f,b);groups=[];owner={};orient={}
    for c in known:
        b.tick()
        if len(c)<2:return None
        if len(c)>=3:groups.append(order(c,b))
    b.tick(1+sum(map(len,groups))*max(1,len(groups).bit_length()));groups.sort()
    for i,g in enumerate(groups):
        for x in g:
            b.tick()
            if abs(x) in owner:return None
            owner[abs(x)]=i;orient[abs(x)]=x
    if not groups:return None
    graph={x:set() for g in groups for x in g};b.tick(1+len(graph))
    for c in known:
        b.tick()
        if len(c)!=2:continue
        a,z=c
        for x in (a,z):
            b.tick()
            if abs(x) in orient and orient[abs(x)]!=-x:return None
            orient[abs(x)]=-x
        if -a in graph and -z in graph:graph[-a].add(-z);graph[-z].add(-a)
    seen=set();buckets=[];location={};missing=None
    for root in order(graph,b):
        b.tick()
        if root in seen:continue
        stack=[root];seen.add(root);comp=[]
        while stack:
            x=stack.pop();comp.append(x);b.tick(1+len(graph[x]))
            for y in graph[x]:
                if y not in seen:seen.add(y);stack.append(y)
        j=len(buckets);buckets.append(comp)
        for x in comp:b.tick();location[x]=j
        # At most one missing pair in all connected components.
        b.tick(1+len(comp));gap=len(comp)*(len(comp)-1)-sum(len(graph[x]) for x in comp)
        if gap:
            if gap!=2 or missing is not None:return None
            for x,y in combinations(comp,2):
                b.tick()
                if y not in graph[x]:missing=(x,y);break
    adj=[];choice={}
    for i,g in enumerate(groups):
        b.tick(1+len(g));js=set()
        for x in g:
            j=location[x];js.add(j);choice.setdefault((i,j),x)
        adj.append(order(js,b))

    def match(skip,blocked):
        left={};right={}
        if len(groups)-len(skip)>len(buckets)-len(blocked):return None
        for root in range(len(groups)):
            b.tick()
            if root in skip:continue
            seen={root};pred={};queue=deque([root]);end=None
            while queue and end is None:
                i=queue.popleft();b.tick()
                for j in adj[i]:
                    b.tick()
                    if j in blocked or j in pred:continue
                    pred[j]=i
                    if j not in right:end=j;break
                    k=right[j]
                    if k not in seen:seen.add(k);queue.append(k)
            if end is None:return None
            while end is not None:
                b.tick();i=pred[end];old=left.get(i);left[i]=end;right[end]=i;end=old
        b.tick(1+len(left));return [choice[i,j] for i,j in left.items()]
    selected=match(set(),set())
    if selected is None and missing is not None:
        x,y=missing;i,j=owner[abs(x)],owner[abs(y)]
        if i!=j:
            selected=match({i,j},{location[x]})
            if selected is not None:selected.extend((x,y))
    if selected is None:return None
    b.tick(1+n+len(selected));model=[orient.get(v,v)<0 for v in range(1,n+1)]
    for x in selected:model[abs(x)-1]=x>0
    c={'decision':'sat','model':model};check(n,f,c,b);return c


def solve(n,f,*,steps=25000,seconds=1.25):
    b=Meter(steps,seconds)
    try:
        c=propose(n,f,b)
        return {'decision':'sat' if c else 'unknown','status':'verified' if c else 'not_found','work_steps':b.used,'certificate':c}
    except Limit:
        return {'decision':'unknown','status':'resource_exhausted','work_steps':steps,'certificate':None}
