"""Data-only, kernel-replayed categorical constructions in families of types.

This is a reviewed grammar of function-category laws, diagram naturality
and universal properties, not an arbitrary CategoryTheory instance generator.
"""
import json
import sqlite3

from remetheon.memory import kernel_composition as c
from remetheon.memory import kernel_invariant_theory as k
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm
from remetheon.memory.proof_discovery import subgraph

PROFILE = tm.MATHLIB_PROFILE
KINDS = ("category", "product_functor", "projection_naturality", "vertical_naturality",
         "product", "coproduct", "dependent_product")


class Builder(k.Graph):
    def const(self, name):
        return self.node("const", name=name)

    def arr(self, a, b):
        return self.binary("arrow", a, b)

    def eq(self, a, b):
        return self.binary("eq", a, b)

    def binders(self, pairs, body, op="forall"):
        for var, domain in reversed(pairs):
            body = self.bind(op, var, domain, body)
        return body

    def pair(self, a, b):
        return self.app(self.const("Prod.mk"), a, b)

    def prod(self, a, b):
        return self.app(self.const("Prod"), a, b)

    def fst(self, x):
        return self.app(self.const("Prod.fst"), x)

    def snd(self, x):
        return self.app(self.const("Prod.snd"), x)

    def conjunction(self, *items):
        body = items[-1]
        for left in reversed(items[:-1]):
            body = self.binary("and", left, body)
        return body

    def implications(self, guards, body):
        for guard in reversed(guards):
            body = self.arr(guard, body)
        return body


def _levels(levels):
    if type(levels) is not list or len(levels) != 3 or any(
            type(n) is not int or n < 0 for n in levels):
        raise ValueError("three explicit nonnegative universe levels required")
    return levels


def _category(g, u, v, w):
    # Function-category identity and composition laws, at independent levels.
    A, B, C, D, f, h, j, x = [g.var() for _ in range(8)]
    fx = g.app(f, x)
    left = g.bind("lambda", x, A, g.app(h, fx))
    z = g.var()
    right = g.bind("lambda", z, B, g.app(j, g.app(h, z)))
    lhs = g.bind("lambda", x, A, g.app(j, g.app(left, x)))
    rhs = g.bind("lambda", x, A, g.app(right, fx))
    identity_a = g.bind("lambda", x, A, x)
    identity_b = g.bind("lambda", z, B, z)
    law = g.conjunction(
        g.eq(g.bind("lambda", x, A, g.app(f, g.app(identity_a, x))), f),
        g.eq(g.bind("lambda", x, A, g.app(identity_b, fx)), f),
        g.eq(lhs, rhs))
    return g.binders([(A,u),(B,v),(C,w),(D,u),(f,g.arr(A,B)),
                      (h,g.arr(B,C)),(j,g.arr(C,D))],law)


def _product_map(g, A, B, K, f):
    p = g.var()
    return g.bind("lambda", p, g.prod(A,K),
                  g.pair(g.app(f,g.fst(p)),g.snd(p)))


def _functor(g,u,v,w,projection):
    A,B,K,f = [g.var() for _ in range(4)]
    p = g.var()
    mapped = _product_map(g,A,B,K,f)
    if projection:
        law = g.all(g.prod(A,K),[p],
                    g.eq(g.fst(g.app(mapped,p)),g.app(f,g.fst(p))))
        return g.binders([(A,u),(B,v),(K,w),(f,g.arr(A,B))],law)
    # A genuine endofunctor fragment on types of one level is obtained
    # by taking all three object levels equal. The general equations
    # also hold for independently chosen source/target levels.
    C,h,x = [g.var() for _ in range(3)]
    identity = g.bind("lambda",x,A,x)
    composed = g.bind("lambda",x,A,g.app(h,g.app(f,x)))
    hm = _product_map(g,B,C,K,h)
    cm = _product_map(g,A,C,K,composed)
    im = _product_map(g,A,A,K,identity)
    law = g.conjunction(
        g.all(g.prod(A,K),[p],g.eq(g.app(im,p),p)),
        g.all(g.prod(A,K),[p],g.eq(g.app(cm,p),g.app(hm,g.app(mapped,p)))))
    return g.binders([(A,u),(B,v),(C,u),(K,w),(f,g.arr(A,B)),(h,g.arr(B,C))],law)


def _vertical(g,u,v,w):
    # A diagram on an arbitrary dependent arrow family H i j.
    # A,B,C are object families, and F,G,J their actions on arrows.
    I,H,A,B,C,F,G,J,alpha,beta = [g.var() for _ in range(10)]
    def action_type(family):
        i,j = g.var(),g.var()
        return g.binders([(i,I),(j,I)],
                         g.arr(g.app(H,i,j),g.arr(g.app(family,i),g.app(family,j))))
    def component_type(src,dst):
        i = g.var()
        return g.binders([(i,I)],g.arr(g.app(src,i),g.app(dst,i)))
    def natural(src, first, second, component):
        i,j,a,x = [g.var() for _ in range(4)]
        lhs = g.app(second,i,j,a,component(i,x))
        rhs = component(j,g.app(first,i,j,a,x))
        return g.binders([(i,I),(j,I),(a,g.app(H,i,j)),(x,g.app(src,i))],g.eq(lhs,rhs))
    aa = lambda i,x:g.app(alpha,i,x)
    bb = lambda i,x:g.app(beta,i,x)
    body = g.implications([natural(A,F,G,aa),natural(B,G,J,bb)],
                          natural(A,F,J,lambda i,x:bb(i,aa(i,x))))
    return g.binders([(I,u),(H,g.arr(I,g.arr(I,v))),
                      (A,g.arr(I,w)),(B,g.arr(I,w)),(C,g.arr(I,w)),
                      (F,action_type(A)),(G,action_type(B)),(J,action_type(C)),
                      (alpha,component_type(A,B)),(beta,component_type(B,C))],body)


def _binary_universal(g,u,v,w,coproduct):
    X,A,B,f,h,m,n,x,y = [g.var() for _ in range(9)]
    if coproduct:
        S = g.app(g.const("Sum"),A,B)
        mediator_type = g.arr(S,X)
        def laws(k):
            return (g.all(A,[x],g.eq(g.app(k,g.app(g.const("Sum.inl"),x)),g.app(f,x))),
                    g.all(B,[y],g.eq(g.app(k,g.app(g.const("Sum.inr"),y)),g.app(h,y))))
        ft,ht = g.arr(A,X),g.arr(B,X)
    else:
        mediator_type = g.arr(X,g.prod(A,B))
        def laws(k):
            return (g.all(X,[x],g.eq(g.fst(g.app(k,x)),g.app(f,x))),
                    g.all(X,[x],g.eq(g.snd(g.app(k,x)),g.app(h,x))))
        ft,ht = g.arr(X,A),g.arr(X,B)
    uniqueness = g.binders([(n,mediator_type)],g.implications(laws(n),g.eq(n,m)))
    body = g.bind("exists",m,mediator_type,g.conjunction(*laws(m),uniqueness))
    return g.binders([(X,u),(A,v),(B,w),(f,ft),(h,ht)],body)


def _dependent_product(g,u,v,w):
    X,I,A,f,m,n,i,x = [g.var() for _ in range(8)]
    product = g.bind("forall",i,I,g.app(A,i))
    mediator_type = g.arr(X,product)
    ft = g.bind("forall",i,I,g.arr(X,g.app(A,i)))
    def law(k):
        return g.binders([(i,I),(x,X)],g.eq(g.app(k,x,i),g.app(f,i,x)))
    uniqueness = g.binders([(n,mediator_type)],g.arr(law(n),g.eq(n,m)))
    body = g.bind("exists",m,mediator_type,g.conjunction(law(m),uniqueness))
    return g.binders([(X,u),(I,v),(A,g.arr(I,w)),(f,ft)],body)


def goal(kind,levels):
    u,v,w = _levels(levels)
    if kind not in KINDS:
        raise ValueError("unknown categorical construction")
    g = Builder()
    u,v,w = [g.node("type",level=n) for n in (u,v,w)]
    if kind == "category":
        root = _category(g,u,v,w)
    elif kind in ("product_functor","projection_naturality"):
        root = _functor(g,u,v,w,kind=="projection_naturality")
    elif kind == "vertical_naturality":
        root = _vertical(g,u,v,w)
    elif kind in ("product","coproduct"):
        root = _binary_universal(g,u,v,w,kind=="coproduct")
    else:
        root = _dependent_product(g,u,v,w)
    return g.finish(root)


PROOFS = {
    "category": "intros; exact ⟨rfl, rfl, rfl⟩",
    "product_functor": ("intros; constructor; · intro p; cases p; rfl; "
                        "· intro p; rfl"),
    "projection_naturality": "intros; rfl",
    "vertical_naturality": ("intro I H A B C F G J alpha beta ha hb i j a x; "
                            "rw [hb, ha]"),
    "product": ("intro X A B f h; refine ⟨fun x => (f x, h x), "
                "(fun _ => rfl), (fun _ => rfl), ?_⟩; "
                "intro n hn1 hn2; funext x; exact Prod.ext (hn1 x) (hn2 x)"),
    "coproduct": ("intro X A B f h; refine ⟨Sum.elim f h, (fun _ => rfl), "
                  "(fun _ => rfl), ?_⟩; intro n hn1 hn2; funext x; "
                  "cases x <;> first | exact hn1 _ | exact hn2 _"),
    "dependent_product": ("intro X I A f; refine ⟨fun x i => f i x, "
                           "(fun _ _ => rfl), ?_⟩; intro n hn; "
                           "funext x i; exact hn i x"),
}
# Use a single tactic sequence, rather than indentation-sensitive bullets.
PROOFS["product_functor"] = "intros; constructor <;> intro p <;> cases p <;> rfl"


def proof(graph,kind,levels):
    if graph != goal(kind,levels):
        raise ValueError("categorical recipe targets a different exact graph")
    return PROOFS[kind]


def admit(memory,kind,levels):
    return c.admit(memory,goal(kind,levels),{
        "kind":"kernel_compose","rule":"categorical_construction",
        "construction":kind,"levels":levels})


class CategoryLab:
    """Durable, single-coordinator agenda of reviewed categorical candidates."""
    def __init__(self,path,memory):
        self.memory = memory
        self.db = sqlite3.connect(path,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS category_task(
          seq INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT NOT NULL,levels TEXT NOT NULL,
          state TEXT NOT NULL DEFAULT 'pending',turns INTEGER NOT NULL DEFAULT 0,
          proof TEXT,UNIQUE(kind,levels));
        CREATE TABLE IF NOT EXISTS category_seed(
          proof TEXT PRIMARY KEY,status TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS category_clock(
          id INTEGER PRIMARY KEY CHECK(id=1),phase INTEGER NOT NULL);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO category_clock VALUES (1,0)")
        self.schedule([0,0,0])

    def close(self):
        self.db.close()

    def schedule(self,levels):
        _levels(levels)
        with self.db:
            for kind in KINDS:
                goal(kind,levels)
                self.db.execute("INSERT OR IGNORE INTO category_task(kind,levels) VALUES (?,?)",
                                (kind,tm._json(levels)))

    def seed(self,rid):
        item = self.memory.replay(rid)
        if item["record"]["profile"] != PROFILE:
            raise ValueError("same-profile source required")
        graph = item["record"]["graph"]
        nodes = subgraph(graph,graph["root"])["nodes"]
        levels = sorted({n["level"] for n in nodes if n["op"]=="type"})
        # A source occurrence proposes candidate universe levels, not proof.
        for level in levels:
            self.schedule([level,level,level])
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO category_seed VALUES (?,'scanned')",(rid,))
        return levels

    def _scan(self):
        for rid, in self.memory.db.execute("SELECT id FROM theorem_record WHERE profile=? ORDER BY id",(PROFILE,)):
            if self.db.execute("SELECT 1 FROM category_seed WHERE proof=?",(rid,)).fetchone():
                continue
            try:
                levels = self.seed(rid)
            except tm.ReplayFailure as exc:
                if exc.report.get("status") in ("deferred","unavailable"):
                    return {"status":exc.report["status"],"source":rid}
                levels = []
            except ValueError:
                levels = []
            with self.db:
                self.db.execute("INSERT OR IGNORE INTO category_seed VALUES (?,'unusable')",(rid,))
            return {"status":"scanned","source":rid,"levels":levels}
        return None

    def result(self,kind,levels):
        expected = goal(kind,levels)
        row = self.db.execute("SELECT state,proof FROM category_task WHERE kind=? AND levels=?",
                              (kind,tm._json(levels))).fetchone()
        if row is None or row[0] != "proved":
            return None
        item = self.memory.replay(row[1])
        if item["record"]["profile"] != PROFILE or item["evidence"]["id"] != ml.contract(expected)["id"]:
            raise ValueError("categorical result proof mismatch")
        return row[1]

    def _work(self):
        row = self.db.execute("SELECT seq,kind,levels FROM category_task WHERE state='pending' ORDER BY turns,seq LIMIT 1").fetchone()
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
            self.db.execute("UPDATE category_task SET state=?,turns=turns+1,proof=? WHERE seq=?",
                            (state,rid,seq))
        return {"status":state,"construction":kind,"levels":levels,"proof":rid}

    def step(self):
        phase = self.db.execute("SELECT phase FROM category_clock WHERE id=1").fetchone()[0]
        first,second = (self._scan,self._work) if phase==0 else (self._work,self._scan)
        event = first()
        if event is None:
            event = second()
        with self.db:
            self.db.execute("UPDATE category_clock SET phase=? WHERE id=1",(1-phase,))
        return event or {"status":"idle"}
