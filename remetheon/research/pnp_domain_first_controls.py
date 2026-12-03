"""Eligible graph controls with independent combinatorial labels."""
from itertools import combinations
import random


def encode(n,edges):
    f=[]
    for i in range(n):
        a=list(range(3*i+1,3*i+4))
        f.extend([[-x,-y] for x,y in combinations(a,2)])
        f.append(a)
    for i,j in sorted(edges):
        f.extend([[-(3*i+k),-(3*j+k)] for k in (1,2,3)])
    return f


def controls():
    rows=[]
    for n in (22,30,50):
        # Even cycles with chords between opposite bipartition classes.
        edges={tuple(sorted((i,(i+1)%n))) for i in range(n)}
        edges.update((i,j) for i in range(0,n,2) for j in range(i+1,n,2) if (i+j)%7==0)
        for bad in (False,True):
            e=edges| (set(combinations(range(4),2)) if bad else set())
            f=encode(n,e)
            random.Random(192813+n+int(bad)).shuffle(f)
            rows.append({"id":f"domain_control_{n}_{int(bad)}","group":"domain_controls",
                         "kind":"domain_control","n":3*n,"clauses":f,"expected":not bad})
    # Gate-eligible but not an exact coloring encoding: remove one
    # cross-color exclusion from a bipartite SAT graph.
    f=encode(22,[(i,(i+1)%22) for i in range(22)])
    rows.append({"id":"domain_partial_edge","group":"domain_controls","kind":"domain_control",
                 "n":66,"clauses":f[:-1],"expected":True})
    return rows
