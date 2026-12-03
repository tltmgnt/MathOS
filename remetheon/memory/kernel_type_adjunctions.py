"""Exact symbolic adjunction and induced-structure obligations.

A finite reviewed schema family, complementary to finite-category search.
No caller source, claimed evidence, or new axioms enter the proof templates.
"""
import json
import sqlite3

from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm
from remetheon.memory import kernel_category_discovery as cat
from remetheon.memory import kernel_universal_structures as u
from remetheon.memory import kernel_composition as c

KINDS = ("currying_naturality", "unit_counit", "reader_monad", "product_comonad",
         "hom_equivalence", "adjunction_triangles")


class Builder(u.Builder):
    def laws(self, pairs, *items):
        return self.binders(pairs,self.conjunction(*items))

    def compose(self, A, f, h):
        x = self.var()
        return self.lam(x,A,self.app(h,self.app(f,x)))


def _currying_naturality(g,u,v,w):
    A,A1,B,B1,C,C1,f,p,q,r,a,b = [g.var() for _ in range(12)]
    # The hom correspondence is natural in both product inputs and output.
    curry = lambda F,D,E:g.lam(a,D,g.lam(b,E,g.app(F,g.pair(a,b))))
    cur = curry(f,A,B)
    x = g.var()
    prepost = g.lam(x,g.prod(A1,B1),g.app(r,g.app(f,g.pair(
                  g.app(p,g.fst(x)),g.app(q,g.snd(x))))))
    lhs = curry(prepost,A1,B1)
    rhs = g.lam(a,A1,g.lam(b,B1,g.app(r,g.app(cur,g.app(p,a),g.app(q,b)))))
    return g.binders([(A,u),(A1,u),(B,v),(B1,v),(C,w),(C1,w),
                      (f,g.arr(g.prod(A,B),C)),(p,g.arr(A1,A)),
                      (q,g.arr(B1,B)),(r,g.arr(C,C1))],g.eq(lhs,rhs))


def _unit_counit(g,u,v,w):
    A,B,C,D,p,q,x,b,z,f = [g.var() for _ in range(10)]
    # eta_A(a)(b) = (a,b), eps_C(f,b) = f(b).
    eta = lambda a,bt:g.lam(b,bt,g.pair(a,b))
    eps = lambda z:g.app(g.fst(z),g.snd(z))
    left = g.all(g.prod(A,B),[z],g.eq(eps(g.pair(eta(g.fst(z),B),g.snd(z))),z))
    right = g.all(g.arr(B,C),[f],g.eq(g.lam(b,B,eps(g.pair(f,b))),f))
    natural_eta = g.all(A,[x],g.eq(
        g.lam(b,B,g.pair(g.app(p,x),b)),
        g.lam(b,B,g.pair(g.app(p,g.fst(g.app(eta(x,B),b))),g.snd(g.app(eta(x,B),b))))))
    natural_eps = g.all(g.prod(g.arr(B,C),B),[z],
        g.eq(g.app(q,eps(z)),eps(g.pair(
            g.compose(B,g.fst(z),q),g.snd(z)))))
    return g.binders([(A,u),(B,v),(C,w),(D,w),(p,g.arr(A,D)),
                      (q,g.arr(C,D))],g.conjunction(left,right,natural_eta,natural_eps))


def _reader(g,u,v,w):
    # Reader T A = B -> A. Unit constant, multiplication diagonal.
    A,B,C,p = [g.var() for _ in range(4)]
    T = lambda a:g.arr(B,a)
    def eta(x):
        b = g.var()
        return g.lam(b,B,x)
    def mu(h):
        b = g.var()
        return g.lam(b,B,g.app(h,b,b))
    def fmap(h,fn):
        b = g.var()
        return g.lam(b,B,fn(g.app(h,b)))
    x,h,j = [g.var() for _ in range(3)]
    left = g.all(T(A),[x],g.eq(mu(eta(x)),x))
    right = g.all(T(A),[x],g.eq(mu(fmap(x,eta)),x))
    assoc = g.all(T(T(T(A))),[h],g.eq(mu(fmap(h,mu)),mu(mu(h))))
    nat_eta = g.all(A,[x],g.eq(fmap(eta(x),lambda a:g.app(p,a)),eta(g.app(p,x))))
    def map_p(f):
        return fmap(f,lambda a:g.app(p,a))
    nat_mu = g.all(T(T(A)),[j],g.eq(map_p(mu(j)),mu(fmap(j,map_p))))
    return g.binders([(A,u),(B,v),(C,w),(p,g.arr(A,C))],
                     g.conjunction(left,right,assoc,nat_eta,nat_mu))


def _comonad(g,u,v,w):
    # S A = A × B. Counit first projection, comultiplication repeats B.
    A,B,C,p,x = [g.var() for _ in range(5)]
    S = lambda a:g.prod(a,B)
    delta = lambda z:g.pair(z,g.snd(z))
    eps = lambda z:g.fst(z)
    fmap = lambda z,fn:g.pair(fn(g.fst(z)),g.snd(z))
    map_p = lambda z:fmap(z,lambda a:g.app(p,a))
    law = g.all(S(A),[x],g.conjunction(
        g.eq(eps(delta(x)),x),
        g.eq(fmap(delta(x),eps),x),
        g.eq(delta(delta(x)),fmap(delta(x),delta)),
        g.eq(g.app(p,eps(x)),eps(map_p(x))),
        g.eq(delta(map_p(x)),fmap(delta(x),map_p))))
    return g.binders([(A,u),(B,v),(C,w),(p,g.arr(A,C))],law)


def _hom_equivalence(g,u,v,w):
    # An equivalence of domain types induces inverse precomposition maps
    # on every function space, naturally in its codomain.
    A,B,C,D,e,d,p,x,y,f,h = [g.var() for _ in range(11)]
    le = g.all(A,[x],g.eq(g.app(d,g.app(e,x)),x))
    ri = g.all(B,[y],g.eq(g.app(e,g.app(d,y)),y))
    pre = lambda f:g.compose(A,e,f)
    inv = lambda f:g.compose(B,d,f)
    left = g.all(g.arr(B,C),[f],g.eq(inv(pre(f)),f))
    right = g.all(g.arr(A,C),[h],g.eq(pre(inv(h)),h))
    natural = g.all(g.arr(B,C),[f],g.eq(pre(g.compose(B,f,p)),g.compose(A,pre(f),p)))
    return g.binders([(A,u),(B,v),(C,w),(D,w),(e,g.arr(A,B)),(d,g.arr(B,A)),
                      (p,g.arr(C,D))],g.implications([le,ri],g.conjunction(left,right,natural)))


def _abstract(g,u,v,w):
    # Hom-set bijection plus the two naturality equations implies the
    # triangles. Object carriers share a level; hom families need not.
    I,J,H,K,L,R,lmap,rmap,hi,ki,hc,kc,phi,psi = [g.var() for _ in range(14)]
    x,x1,y,y1,f,h,z = [g.var() for _ in range(7)]
    lx = lambda x:g.app(L,x)
    ry = lambda y:g.app(R,y)
    hom = lambda a,b:g.app(H,a,b)
    kom = lambda a,b:g.app(K,a,b)
    idh = lambda a:g.app(hi,a)
    idk = lambda a:g.app(ki,a)
    ch = lambda a,b,d,f,h:g.app(hc,a,b,d,f,h)
    ck = lambda a,b,d,f,h:g.app(kc,a,b,d,f,h)
    lm = lambda a,b,f:g.app(lmap,a,b,f)
    rm = lambda a,b,f:g.app(rmap,a,b,f)
    ph = lambda a,b,f:g.app(phi,a,b,f)
    ps = lambda a,b,f:g.app(psi,a,b,f)
    def action(dom,src,dst,ob):
        a,b = g.var(),g.var()
        return g.binders([(a,dom),(b,dom)],g.arr(src(a,b),dst(ob(a),ob(b))))
    def identity(dom,hom):
        a = g.var()
        return g.binders([(a,dom)],hom(a,a))
    def composition(dom,hom):
        a,b,d = [g.var() for _ in range(3)]
        return g.binders([(a,dom),(b,dom),(d,dom)],g.arr(hom(a,b),g.arr(hom(b,d),hom(a,d))))
    ph_type = g.binders([(x,I),(y,J)],g.arr(kom(lx(x),y),hom(x,ry(y))))
    ps_type = g.binders([(x,I),(y,J)],g.arr(hom(x,ry(y)),kom(lx(x),y)))
    invk = g.binders([(x,I),(y,J),(f,kom(lx(x),y))],g.eq(ps(x,y,ph(x,y,f)),f))
    invh = g.binders([(x,I),(y,J),(f,hom(x,ry(y)))],g.eq(ph(x,y,ps(x,y,f)),f))
    hir = g.binders([(x,I),(x1,I),(f,hom(x,x1))],g.eq(ch(x,x1,x1,f,idh(x1)),f))
    kil = g.binders([(y,J),(y1,J),(f,kom(y,y1))],g.eq(ck(y,y,y1,idk(y),f),f))
    nx = g.binders([(x,I),(x1,I),(y,J),(f,hom(x,x1)),(h,hom(x1,ry(y)))],
        g.eq(ps(x,y,ch(x,x1,ry(y),f,h)),ck(lx(x),lx(x1),y,lm(x,x1,f),ps(x1,y,h))))
    ny = g.binders([(x,I),(y,J),(y1,J),(f,kom(lx(x),y)),(h,kom(y,y1))],
        g.eq(ph(x,y1,ck(lx(x),y,y1,f,h)),ch(x,ry(y),ry(y1),ph(x,y,f),rm(y,y1,h))))
    eta = lambda a:ph(a,lx(a),idk(lx(a)))
    eps = lambda b:ps(ry(b),b,idh(ry(b)))
    ltri = g.all(I,[x],g.eq(ck(lx(x),lx(ry(lx(x))),lx(x),
                    lm(x,ry(lx(x)),eta(x)),eps(lx(x))),idk(lx(x))))
    rtri = g.all(J,[y],g.eq(ch(ry(y),ry(lx(ry(y))),ry(y),
                    eta(ry(y)),rm(lx(ry(y)),y,eps(y))),idh(ry(y))))
    pairs = [(I,u),(J,u),(H,g.arr(I,g.arr(I,v))),(K,g.arr(J,g.arr(J,w))),
             (L,g.arr(I,J)),(R,g.arr(J,I)),
             (lmap,action(I,hom,kom,lx)),(rmap,action(J,kom,hom,ry)),
             (hi,identity(I,hom)),(ki,identity(J,kom)),
             (hc,composition(I,hom)),(kc,composition(J,kom)),
             (phi,ph_type),(psi,ps_type)]
    return g.binders(pairs,g.implications([invk,invh,hir,kil,nx,ny],g.conjunction(ltri,rtri)))


GENERATORS = (_currying_naturality,_unit_counit,_reader,_comonad,_hom_equivalence,_abstract)
PROOFS = {
    "currying_naturality":"intros; rfl",
    "unit_counit":("intro A B C D p q; exact ⟨(fun z => by cases z; rfl), "
                  "(fun f => rfl), (fun x => rfl), (fun z => rfl)⟩"),
    "reader_monad": "intros; exact ⟨(fun x => rfl), (fun x => rfl), (fun h => rfl), (fun x => rfl), (fun j => rfl)⟩",
    "product_comonad": "intros; exact ⟨rfl, (by cases ‹_ × _›; rfl), rfl, rfl, rfl⟩",
    "hom_equivalence": ("intro A B C D e d p hl hr; exact ⟨"
                        "(fun f => funext (fun y => by change f (e (d y)) = f y; rw [hr y])), "
                        "(fun h => funext (fun x => by change h (d (e x)) = h x; rw [hl x])), (fun f => rfl)⟩"),
    "adjunction_triangles": (
        "intro I J H K L R lm rm hi ki hc kc phi psi invk invh hir kil nx ny; "
        "exact ⟨(fun x => by rw [← nx x (R (L x)) (L x) (phi x (L x) (ki (L x))) (hi (R (L x))), hir, invk]), "
        "(fun y => by rw [← ny (R y) (L (R y)) y (ki (L (R y))) (psi (R y) y (hi (R y))), kil, invh])⟩"),
}
PROOFS["product_comonad"] = (
    "intro A B C p x; cases x; exact ⟨rfl, rfl, rfl, rfl, rfl⟩")


def goal(kind,levels):
    cat._levels(levels)
    if kind not in KINDS:
        raise ValueError("unknown adjunction construction")
    g = Builder()
    uvw = [g.node("type",level=n) for n in levels]
    return g.finish(GENERATORS[KINDS.index(kind)](g,*uvw))


def recipe(kind,levels):
    goal(kind,levels)
    return {"kind":"kernel_compose","rule":"type_adjunction",
            "construction":kind,"levels":levels}


def proof(graph,kind,levels):
    if graph != goal(kind,levels):
        raise ValueError("adjunction recipe targets a different exact graph")
    return PROOFS[kind]


def admit(memory,kind,levels):
    return c.admit(memory,goal(kind,levels),recipe(kind,levels))


class AdjunctionLab:
    """Separate durable symbolic frontier; no finite-category enumeration."""
    def __init__(self,path,memory):
        self.memory = memory
        self.db = sqlite3.connect(path,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS type_adjunction_task(
            seq INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT NOT NULL,levels TEXT NOT NULL,
            state TEXT NOT NULL DEFAULT 'pending',turns INTEGER NOT NULL DEFAULT 0,
            proof TEXT,UNIQUE(kind,levels));
        CREATE TABLE IF NOT EXISTS type_adjunction_cursor(
            id INTEGER PRIMARY KEY CHECK(id=1),levels TEXT NOT NULL,
            kind INTEGER NOT NULL,phase INTEGER NOT NULL);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO type_adjunction_cursor VALUES (1,'[0,0,0]',0,0)")

    def close(self):
        self.db.close()

    def _schedule(self,kind,levels):
        goal(kind,levels)
        self.db.execute("INSERT OR IGNORE INTO type_adjunction_task(kind,levels) VALUES (?,?)",
                        (kind,tm._json(levels)))

    def schedule(self,levels):
        cat._levels(levels)
        with self.db:
            for kind in KINDS:
                self._schedule(kind,levels)

    def _expand(self):
        raw,index = self.db.execute("SELECT levels,kind FROM type_adjunction_cursor WHERE id=1").fetchone()
        levels = json.loads(raw)
        kind = KINDS[index]
        with self.db:
            self._schedule(kind,levels)
            nxt = index+1
            cursor = levels
            if nxt == len(KINDS):
                cursor,nxt = u.next_levels(levels),0
            self.db.execute("UPDATE type_adjunction_cursor SET levels=?,kind=? WHERE id=1",
                            (tm._json(cursor),nxt))
        return {"status":"proposed","construction":kind,"levels":levels}

    def result(self,kind,levels):
        expected = goal(kind,levels)
        row = self.db.execute("SELECT state,proof FROM type_adjunction_task WHERE kind=? AND levels=?",
                              (kind,tm._json(levels))).fetchone()
        if row is None or row[0]!="proved":
            return None
        item = self.memory.replay(row[1])
        if item["record"]["profile"]!=tm.MATHLIB_PROFILE or item["evidence"]["id"]!=ml.contract(expected)["id"]:
            raise ValueError("adjunction result proof mismatch")
        return row[1]

    def _work(self):
        row = self.db.execute("SELECT seq,kind,levels FROM type_adjunction_task WHERE state='pending' ORDER BY turns+seq,seq LIMIT 1").fetchone()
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
            self.db.execute("UPDATE type_adjunction_task SET state=?,turns=turns+1,proof=? WHERE seq=?",
                            (state,rid,seq))
        return {"status":state,"construction":kind,"levels":levels,"proof":rid}

    def step(self):
        phase = self.db.execute("SELECT phase FROM type_adjunction_cursor WHERE id=1").fetchone()[0]
        event = (self._work() or self._expand()) if phase else self._expand()
        with self.db:
            self.db.execute("UPDATE type_adjunction_cursor SET phase=? WHERE id=1",(1-phase,))
        return event
