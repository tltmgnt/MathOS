"""Reviewed symbolic higher-structure obligations, exact kernel replay only."""
import json
import sqlite3

from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm
from remetheon.memory import kernel_category_discovery as cat
from remetheon.memory import kernel_universal_structures as u
from remetheon.memory import kernel_type_adjunctions as adj
from remetheon.memory import kernel_composition as c

KINDS = ("reader_kleisli","reader_free_algebra","reader_algebra_morphisms",
         "state_monad","horizontal_interchange","product_coherence")


class Builder(adj.Builder):
    def reader(self,B):
        def pure(x):
            b = self.var()
            return self.lam(b,B,x)
        def bind(h,f):
            b = self.var()
            return self.lam(b,B,self.app(f,self.app(h,b),b))
        def mu(h):
            b = self.var()
            return self.lam(b,B,self.app(h,b,b))
        def fmap(f,h):
            b = self.var()
            return self.lam(b,B,self.app(f,self.app(h,b)))
        return pure,bind,mu,fmap


def _kleisli(g,u,v,w):
    A,B,C,D,E,f,h,j,x = [g.var() for _ in range(9)]
    T = lambda a:g.arr(E,a)
    pure,bind,_,_ = g.reader(E)
    def comp(A,f,h):
        z = g.var()
        return g.lam(z,A,bind(g.app(f,z),h))
    z = g.var()
    identity_a = g.lam(z,A,pure(z))
    identity_b = g.lam(z,B,pure(z))
    law = g.conjunction(g.eq(comp(A,identity_a,f),f),
                        g.eq(comp(A,f,identity_b),f),
                        g.eq(comp(A,comp(A,f,h),j),comp(A,f,comp(B,h,j))))
    return g.binders([(A,u),(B,v),(C,w),(D,u),(E,w),(f,g.arr(A,T(B))),
                      (h,g.arr(B,T(C))),(j,g.arr(C,T(D)))],law)


def _free(g,u,v,w):
    A,B,C,p,x,h = [g.var() for _ in range(6)]
    T = lambda a:g.arr(B,a)
    pure,_,mu,fmap = g.reader(B)
    z = g.var()
    mu_a = g.lam(z,T(T(A)),mu(z))
    map_p = g.lam(z,T(A),fmap(p,z))
    unit = g.all(T(A),[x],g.eq(mu(pure(x)),x))
    assoc = g.all(T(T(T(A))),[h],g.eq(mu(mu(h)),mu(fmap(mu_a,h))))
    morphism = g.all(T(T(A)),[h],g.eq(g.app(map_p,mu(h)),mu(fmap(map_p,h))))
    return g.binders([(A,u),(B,v),(C,w),(p,g.arr(A,C))],
                     g.conjunction(unit,assoc,morphism))


def _algebras(g,u,v,w):
    A,B,C,E,a,b,d,f,h = [g.var() for _ in range(9)]
    T = lambda a:g.arr(E,a)
    pure,_,mu,fmap = g.reader(E)
    def algebra(A,a):
        x,z = g.var(),g.var()
        return g.conjunction(g.all(A,[x],g.eq(g.app(a,pure(x)),x)),
            g.all(T(T(A)),[z],g.eq(g.app(a,mu(z)),g.app(a,fmap(a,z)))))
    def preserves(A,a,b,f):
        z = g.var()
        return g.all(T(A),[z],g.eq(g.app(f,g.app(a,z)),g.app(b,fmap(f,z))))
    x = g.var()
    identity = g.lam(x,A,x)
    body = g.implications([algebra(A,a),algebra(B,b),algebra(C,d),
                           preserves(A,a,b,f),preserves(B,b,d,h)],
                          g.conjunction(preserves(A,a,a,identity),
                                        preserves(A,a,d,g.compose(A,f,h))))
    return g.binders([(A,u),(B,v),(C,w),(E,w),(a,g.arr(T(A),A)),
                      (b,g.arr(T(B),B)),(d,g.arr(T(C),C)),
                      (f,g.arr(A,B)),(h,g.arr(B,C))],body)


def _state(g,u,v,w):
    # State T A = S -> A × S is R L for the product/exponential adjunction.
    A,B,C,S,p = [g.var() for _ in range(5)]
    T = lambda a:g.arr(S,g.prod(a,S))
    def pure(x):
        s = g.var()
        return g.lam(s,S,g.pair(x,s))
    def bind(m,f):
        s = g.var()
        result = g.app(m,s)
        return g.lam(s,S,g.app(f,g.fst(result),g.snd(result)))
    def fmap(m,p):
        s = g.var()
        r = g.app(m,s)
        return g.lam(s,S,g.pair(g.app(p,g.fst(r)),g.snd(r)))
    x,m,f,h = [g.var() for _ in range(4)]
    b = g.var()
    pure_b = g.lam(b,B,pure(b))
    # Left/right units and bind associativity, with natural action on pure.
    left = g.binders([(x,A),(f,g.arr(A,T(B)))],g.eq(bind(pure(x),f),g.app(f,x)))
    right = g.all(T(B),[m],g.eq(bind(m,pure_b),m))
    a = g.var()
    composed = g.lam(a,A,bind(g.app(f,a),h))
    assoc = g.binders([(m,T(A)),(f,g.arr(A,T(B))),(h,g.arr(B,T(C)))],
                       g.eq(bind(bind(m,f),h),bind(m,composed)))
    natural = g.all(A,[x],g.eq(fmap(pure(x),p),pure(g.app(p,x))))
    return g.binders([(A,u),(B,v),(C,w),(S,w),(p,g.arr(A,C))],
                     g.conjunction(left,right,assoc,natural))


def _interchange(g,u,v,w):
    # Pointwise horizontal interchange, for three component types A,B,C.
    # P,Q have actions on functions; beta : P => Q is natural.
    # gamma : Q => R is evaluated at C; its naturality is not needed here.
    P,Q,R,pm,qm,beta,gamma,A,B,C,f,h,x = [g.var() for _ in range(13)]
    def action(F):
        a,b = g.var(),g.var()
        return g.binders([(a,u),(b,u)],g.arr(g.arr(a,b),g.arr(g.app(F,a),g.app(F,b))))
    def component(F,G):
        a = g.var()
        return g.binders([(a,u)],g.arr(g.app(F,a),g.app(G,a)))
    a,b,d,m,n,z = [g.var() for _ in range(6)]
    pp = lambda a,b,f,x:g.app(pm,a,b,f,x)
    qq = lambda a,b,f,x:g.app(qm,a,b,f,x)
    be = lambda a,x:g.app(beta,a,x)
    ga = lambda a,x:g.app(gamma,a,x)
    comp = g.binders([(a,u),(b,u),(d,u),(m,g.arr(a,b)),(n,g.arr(b,d)),(z,g.app(P,a))],
                     g.eq(pp(a,d,g.compose(a,m,n),z),pp(b,d,n,pp(a,b,m,z))))
    natural = g.binders([(a,u),(b,u),(m,g.arr(a,b)),(z,g.app(P,a))],
                        g.eq(qq(a,b,m,be(a,z)),be(b,pp(a,b,m,z))))
    lhs = ga(C,be(C,pp(A,C,g.compose(A,f,h),x)))
    rhs = ga(C,qq(B,C,h,be(B,pp(A,B,f,x))))
    body = g.implications([comp,natural],g.binders([(A,u),(B,u),(C,u),
                         (f,g.arr(A,B)),(h,g.arr(B,C)),(x,g.app(P,A))],g.eq(lhs,rhs)))
    return g.binders([(P,g.arr(u,v)),(Q,g.arr(u,w)),(R,g.arr(u,w)),
                      (pm,action(P)),(qm,action(Q)),(beta,component(P,Q)),
                      (gamma,component(Q,R))],body)


def _coherence(g,u,v,w):
    A,B,C,D,x,y = [g.var() for _ in range(6)]
    p = g.pair
    fst,snd = g.fst,g.snd
    assoc = lambda x:p(fst(fst(x)),p(snd(fst(x)),snd(x)))
    source = g.prod(g.prod(g.prod(A,B),C),D)
    path1 = assoc(assoc(x))
    path2 = assoc(p(assoc(fst(x)),snd(x)))
    path2 = p(fst(path2),assoc(snd(path2)))
    pentagon = g.all(source,[x],g.eq(path1,path2))
    unit = g.const("Unit")
    tri_source = g.prod(g.prod(A,unit),B)
    tri_left = p(fst(fst(y)),snd(y))
    z = assoc(y)
    tri_right = p(fst(z),snd(snd(z)))
    triangle = g.all(tri_source,[y],g.eq(tri_left,tri_right))
    return g.binders([(A,u),(B,v),(C,w),(D,u)],g.conjunction(pentagon,triangle))


GENERATORS = (_kleisli,_free,_algebras,_state,_interchange,_coherence)
PROOFS = {
    "reader_kleisli":"intros; exact ⟨rfl,rfl,rfl⟩",
    "reader_free_algebra":"intros; exact ⟨(fun x => rfl),(fun h => rfl),(fun h => rfl)⟩",
    "reader_algebra_morphisms":(
        "intro A B C E a b d f h ha hb hd hf hh; refine ⟨(fun z => rfl), ?_⟩; "
        "intro z; change h (f (a z)) = d (fun e => h (f (z e))); "
        "rw [hf z]; exact hh (fun e => f (z e))"),
    "state_monad":(
        "intro A B C S p; refine ⟨(fun x f => rfl), ?_, (fun m f h => rfl), (fun x => rfl)⟩; "
        "intro m; funext s; cases m s; rfl"),
    "horizontal_interchange":(
        "intro P Q R pm qm beta gamma hc hn A B C f h x; "
        "rw [hc A B C f h x, hn B C h (pm A B f x)]"),
    "product_coherence":"intros; exact ⟨(fun x => rfl),(fun y => rfl)⟩",
}


def goal(kind,levels):
    cat._levels(levels)
    if kind not in KINDS:
        raise ValueError("unknown higher coherence construction")
    g = Builder()
    uvw = [g.node("type",level=n) for n in levels]
    return g.finish(GENERATORS[KINDS.index(kind)](g,*uvw))


def recipe(kind,levels):
    goal(kind,levels)
    return {"kind":"kernel_compose","rule":"higher_coherence",
            "construction":kind,"levels":levels}


def proof(graph,kind,levels):
    if graph != goal(kind,levels):
        raise ValueError("higher coherence recipe targets a different exact graph")
    return PROOFS[kind]


def admit(memory,kind,levels):
    return c.admit(memory,goal(kind,levels),recipe(kind,levels))


class HigherCoherenceLab:
    """Durable higher-structure schema frontier."""
    def __init__(self,path,memory):
        self.memory = memory
        self.db = sqlite3.connect(path,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS higher_coherence_task(
            seq INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT NOT NULL,levels TEXT NOT NULL,
            state TEXT NOT NULL DEFAULT 'pending',turns INTEGER NOT NULL DEFAULT 0,
            proof TEXT,UNIQUE(kind,levels));
        CREATE TABLE IF NOT EXISTS higher_coherence_cursor(
            id INTEGER PRIMARY KEY CHECK(id=1),levels TEXT NOT NULL,
            kind INTEGER NOT NULL,phase INTEGER NOT NULL);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO higher_coherence_cursor VALUES (1,'[0,0,0]',0,0)")

    def close(self):
        self.db.close()

    def _schedule(self,kind,levels):
        goal(kind,levels)
        self.db.execute("INSERT OR IGNORE INTO higher_coherence_task(kind,levels) VALUES (?,?)",
                        (kind,tm._json(levels)))

    def schedule(self,levels):
        cat._levels(levels)
        with self.db:
            for kind in KINDS:
                self._schedule(kind,levels)

    def _expand(self):
        raw,index = self.db.execute("SELECT levels,kind FROM higher_coherence_cursor WHERE id=1").fetchone()
        levels = json.loads(raw)
        kind = KINDS[index]
        with self.db:
            self._schedule(kind,levels)
            nxt = index+1
            cursor = levels
            if nxt == len(KINDS):
                cursor,nxt = u.next_levels(levels),0
            self.db.execute("UPDATE higher_coherence_cursor SET levels=?,kind=? WHERE id=1",
                            (tm._json(cursor),nxt))
        return {"status":"proposed","construction":kind,"levels":levels}

    def result(self,kind,levels):
        expected = goal(kind,levels)
        row = self.db.execute("SELECT state,proof FROM higher_coherence_task WHERE kind=? AND levels=?",
                              (kind,tm._json(levels))).fetchone()
        if row is None or row[0]!="proved":
            return None
        item = self.memory.replay(row[1])
        if item["record"]["profile"]!=tm.MATHLIB_PROFILE or item["evidence"]["id"]!=ml.contract(expected)["id"]:
            raise ValueError("higher coherence result proof mismatch")
        return row[1]

    def _work(self):
        row = self.db.execute("SELECT seq,kind,levels FROM higher_coherence_task WHERE state='pending' ORDER BY turns+seq,seq LIMIT 1").fetchone()
        if row is None:
            return None
        seq,kind,raw = row
        levels = json.loads(raw)
        rid = None
        try:
            rid = admit(self.memory,kind,levels)
            state = "proved"
        except tm.ReplayFailure as exc:
            state = "pending" if exc.report.get("status") in ("deferred","unavailable") else "unresolved"
        except ValueError:
            state = "unresolved"
        with self.db:
            self.db.execute("UPDATE higher_coherence_task SET state=?,turns=turns+1,proof=? WHERE seq=?",
                            (state,rid,seq))
        return {"status":state,"construction":kind,"levels":levels,"proof":rid}

    def step(self):
        phase = self.db.execute("SELECT phase FROM higher_coherence_cursor WHERE id=1").fetchone()[0]
        event = (self._work() or self._expand()) if phase else self._expand()
        with self.db:
            self.db.execute("UPDATE higher_coherence_cursor SET phase=? WHERE id=1",(1-phase,))
        return event
