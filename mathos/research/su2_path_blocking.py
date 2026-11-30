"""Exact SU(2) path blocking in rational unit-quaternion coordinates.

Algebraic gauge covariance only; no gauge-field integration or spectral gap.
"""
from mathos.research.analytic_intervals import rational, pack

IDENTITY = (1,0,0,0)


def unit(q):
    q = tuple(map(rational,q))
    if len(q)!=4 or sum(x*x for x in q)!=1:
        raise ValueError("rational unit quaternion required")
    return q


def _mul(q,r):
    a,b,c,d=q
    e,f,g,h=r
    return (a*e-b*f-c*g-d*h, a*f+b*e+c*h-d*g,
            a*g-b*h+c*e+d*f, a*h+b*g-c*f+d*e)


def _inv(q):
    return (q[0],-q[1],-q[2],-q[3])


def block_path(vertices, links, gauges=None):
    """Path of ordered vertices, edge triples (source,target,SU2 link).
    Reverse traversal uses inverse. Gauge acts as g_u U_uv g_v^{-1}.
    """
    path=list(vertices)
    if len(path)<2 or any(u==v for u,v in zip(path,path[1:])):
        raise ValueError("nontrivial path with distinct consecutive vertices required")
    edges={}
    for u,v,q in links:
        if u==v or (u,v) in edges or (v,u) in edges:
            raise ValueError("duplicate or self link")
        edges[u,v]=unit(q)
    gauges={} if gauges is None else {v:unit(q) for v,q in gauges.items()}
    def g(v):
        return gauges.get(v,IDENTITY)
    original=transformed=IDENTITY
    for u,v in zip(path,path[1:]):
        if (u,v) in edges:
            q=edges[u,v]
        elif (v,u) in edges:
            q=_inv(edges[v,u])
        else:
            raise ValueError("path edge unavailable")
        original=_mul(original,q)
        transformed=_mul(transformed,_mul(_mul(g(u),q),_inv(g(v))))
    expected=_mul(_mul(g(path[0]),original),_inv(g(path[-1])))
    if transformed!=expected:
        raise ArithmeticError("gauge telescoping identity violated")
    closed=path[0]==path[-1]
    return {"schema":"su2-path-blocking/v1",
            "holonomy":list(map(pack,original)),
            "transformed_holonomy":list(map(pack,transformed)),
            "endpoint_covariance":True,
            "closed_loop":closed,
            "normalized_wilson_trace":pack(original[0]) if closed else None,
            "transformed_wilson_trace":pack(transformed[0]) if closed else None,
            "scope":"exact rational SU2 path multiplication, not gauge measure RG"}
