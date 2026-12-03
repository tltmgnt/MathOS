"""Eligible planted and contradictory large-CNF controls."""
from .pnp_domain_first_controls import controls as old_controls


def controls():
    rows=old_controls()
    n=132
    # Distinct cyclic scopes, every clause satisfied by all-true.
    f=[[i+1,(i+a)%n+1,-((i+b)%n+1)]
       for i in range(n) for a,b in ((1,3),(2,7),(4,11))]
    for bad in (False,True):
        g=f+([[1,2],[1,-2],[-1,2],[-1,-2]] if bad else [])
        rows.append({"id":f"focused_control_{int(bad)}","group":"focused_controls",
                     "kind":"domain_control","n":n,"clauses":g,"expected":not bad})
    return rows
