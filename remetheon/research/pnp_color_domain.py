"""Three-color domain propagation with reversible exact search.

SAT-only proposer: even a closed search is not an UNSAT certificate.
Recognition and original model verification are shared with the frozen
coloring route, not inferred from file names or external labels.
"""
from .pnp_coloring_repair import recognize
from remetheon.research.pnp_structural_kernel import Budget, Exhausted, validate
from remetheon.research.pnp_hall_certificate import verify as verify_model


def propose(n,clauses,b):
    f=validate(n,clauses)
    structure=recognize(n,f,b)
    if structure is None:
        return "unrecognized",None
    groups,adj=structure
    g=len(groups)
    b.tick(g*(1+g.bit_length()))
    order=sorted(range(g),key=lambda i:(-len(adj[i]),i))
    domain=[7]*g
    trail=[]
    nodes=failed=0

    def restrict(i,m):
        b.tick()
        trail.append((i,domain[i]))
        domain[i]=m

    def assign(i,m):
        queue=[i]
        restrict(i,m)
        head=0
        while head<len(queue):
            v=queue[head]
            head+=1
            b.tick()
            c=domain[v]
            for j in adj[v]:
                b.tick()
                if not domain[j]&c:
                    continue
                r=domain[j]&~c
                if not r:
                    return False
                restrict(j,r)
                if r.bit_count()==1:
                    queue.append(j)
        return True

    def undo(k):
        while len(trail)>k:
            b.tick()
            i,m=trail.pop()
            domain[i]=m

    def dfs():
        nonlocal nodes,failed
        b.tick()
        nodes+=1
        v=-1
        # Degree order is static; MRV wins. The first domain of size
        # two is optimal, so later vertices need not be scanned.
        for i in order:
            b.tick()
            k=domain[i].bit_count()
            if k==2:
                v=i
                break
            if k==3 and v<0:
                v=i
        if v<0:
            return True
        for m in (1,2,4):
            if domain[v]&m:
                k=len(trail)
                if assign(v,m) and dfs():
                    return True
                undo(k)
                failed+=1
        return False

    # Exact recognition establishes color permutation symmetry.
    # Fixing the maximum-degree vertex to color 0 preserves existence.
    if not assign(order[0],1) or not dfs():
        return "no_model",None
    model=[False]*n
    for i,a in enumerate(groups):
        b.tick()
        model[a[domain[i].bit_length()-1]-1]=True
    return "replayed",{"decision":"sat","certificate":model,"nodes":nodes,
                       "failed_branches":failed}


def attempt(n,f,total,seconds):
    b=Budget(seconds=seconds,max_steps=total,max_cells=200_000)
    try:
        status,p=propose(n,f,b)
        if p is not None:
            verify_model(n,f,p,b)
    except Exhausted:
        status,p="resource_exhausted",None
    return {"decision":"sat" if p else "unknown","proof":p,
            "status":status,"work_steps":b.steps}


def replay(n,f,r,total):
    w,p=r["work_steps"],r["proof"]
    if type(w) is not int or not 0<=w<=total:
        raise ValueError("invalid work")
    if r["status"]=="replayed":
        if r["decision"]!="sat" or p is None or p["decision"]!="sat":
            raise ValueError("missing SAT certificate")
        for k in ("nodes","failed_branches"):
            if type(p[k]) is not int or p[k]<0:
                raise ValueError("invalid observed statistic")
        verify_model(n,f,p,Budget(seconds=15,max_steps=4_000_000,max_cells=200_000))
    elif (r["status"] not in ("unrecognized","resource_exhausted","no_model")
          or p is not None or r["decision"]!="unknown"):
        raise ValueError("invalid unknown")
    return True
