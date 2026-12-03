"""Bounded focused SAT repair with deterministic xorshift32.

Occurrence counts are literal-occurrence counts (including duplicate
and complementary literals); break score is a heuristic only.
Every credited SAT model is checked against the original CNF.
"""
from remetheon.research.pnp_structural_kernel import Budget, Exhausted, validate
from remetheon.research.pnp_hall_certificate import verify as verify_model

SEEDS=(7,192914,1,42)


def propose(n,clauses,b,seed):
    f=validate(n,clauses)
    if seed not in SEEDS:
        raise ValueError("unregistered seed")
    if any(not c for c in f):
        return "empty_clause",None
    def rand(k):
        nonlocal seed
        seed^=(seed<<13)&0xffffffff
        seed^=seed>>17
        seed^=(seed<<5)&0xffffffff
        seed&=0xffffffff
        return seed%k
    b.tick(n+1)
    a=[bool(rand(2)) for _ in range(n+1)]
    occ=[[] for _ in a]
    sat=[]
    bad=[]
    pos=[-1]*len(f)
    def truth(x):
        return a[abs(x)]==(x>0)
    def mark(i):
        if sat[i]==0 and pos[i]<0:
            pos[i]=len(bad)
            bad.append(i)
        elif sat[i] and pos[i]>=0:
            k=pos[i]
            j=bad.pop()
            if k<len(bad):
                bad[k]=j
                pos[j]=k
            pos[i]=-1
    for i,c in enumerate(f):
        b.tick(1+len(c))
        sat.append(sum(truth(x) for x in c))
        for x in c:
            occ[abs(x)].append((i,x))
        mark(i)
    b.cells(4*(n+1)+3*len(f)+sum(map(len,f)))
    flips=0
    while bad:
        b.tick()
        c=f[bad[rand(len(bad))]]
        choices=[]
        best=float("inf")
        for x in c:
            v=abs(x)
            score=0
            for i,l in occ[v]:
                b.tick()
                if sat[i]==1 and truth(l):
                    score+=1
            if score<best:
                best=score
                choices=[v]
            elif score==best:
                choices.append(v)
        v=abs(c[rand(len(c))]) if best>0 and rand(100)<45 else choices[rand(len(choices))]
        a[v]=not a[v]
        flips+=1
        for i,l in occ[v]:
            b.tick()
            sat[i]+=1 if truth(l) else -1
            mark(i)
    return "replayed",{"decision":"sat","certificate":a[1:],"flips":flips}


def attempt(n,f,total,seconds,*,seed=7):
    b=Budget(seconds=seconds,max_steps=total,max_cells=200_000)
    try:
        status,p=propose(n,f,b,seed)
        if p is not None:
            verify_model(n,f,p,b)
    except Exhausted:
        status,p="resource_exhausted",None
    return {"decision":"sat" if p else "unknown","proof":p,
            "status":status,"work_steps":b.steps,"seed":seed}


def replay(n,f,r,total,*,seed=7):
    w,p=r["work_steps"],r["proof"]
    if seed not in SEEDS or r["seed"]!=seed or type(w) is not int or not 0<=w<=total:
        raise ValueError("invalid seed or work")
    if r["status"]=="replayed":
        if r["decision"]!="sat" or p is None or p["decision"]!="sat":
            raise ValueError("missing model")
        if type(p["flips"]) is not int or p["flips"]<0:
            raise ValueError("invalid observed flips")
        verify_model(n,f,p,Budget(seconds=15,max_steps=4_000_000,max_cells=200_000))
    elif (r["status"] not in ("empty_clause","resource_exhausted")
          or p is not None or r["decision"]!="unknown"):
        raise ValueError("invalid unknown")
    return True
