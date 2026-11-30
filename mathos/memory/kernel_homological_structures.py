"""Symbolic local chain-complex, exactness and homology quotient obligations.

All propositions use explicit data and hypotheses; no global group instances
or caller-provided Lean source are created.
"""
import json
import sqlite3

from mathos.memory import mathlib_adapter as ml
from mathos.memory import theorem_memory as tm
from mathos.memory import kernel_category_discovery as cat
from mathos.memory import kernel_universal_structures as u
from mathos.memory import kernel_composition as c

KINDS = ("boundary_cycles","chain_map","exactness","contracting_homotopy",
         "homology_factor","homology_map","homotopy_invariance")


class Builder(u.Builder):
    def cycle(self,B,d,zero):
        x = self.var()
        return self.subtype(x,B,self.eq(self.app(d,x),zero))

    def boundary_relation(self,Z,A,b,add):
        x,y,a = [self.var() for _ in range(3)]
        return self.lam(x,Z,self.lam(y,Z,self.exists([(a,A)],
            self.eq(y,self.app(add,x,self.app(b,a))))))

    def quotient(self,rel):
        return self.app(self.const("Quot"),rel)

    def qmk(self,rel,x):
        return self.app(self.const("Quot.mk"),rel,x)


def _cycles(g,u,v,w):
    A,B,C,b,d,zero,x,z = [g.var() for _ in range(8)]
    Z = g.cycle(B,d,zero)
    square = g.all(A,[x],g.eq(g.app(d,g.app(b,x)),zero))
    def laws(f):
        return [g.all(A,[x],g.eq(g.val(g.app(f,x)),g.app(b,x)))]
    body = g.arr(square,g.mediator(g.arr(A,Z),laws))
    return g.binders([(A,u),(B,v),(C,w),(b,g.arr(A,B)),(d,g.arr(B,C)),(zero,C)],body)


def _chain_map(g,u,v,w):
    A,B,C,A1,B1,C1,b,d,b1,d1,f,h,j,z,z1,x,y = [g.var() for _ in range(17)]
    Z,Z1 = g.cycle(B,d,z),g.cycle(B1,d1,z1)
    square = g.all(A,[x],g.eq(g.app(d,g.app(b,x)),z))
    square1 = g.all(A1,[x],g.eq(g.app(d1,g.app(b1,x)),z1))
    commute_b = g.all(A,[x],g.eq(g.app(h,g.app(b,x)),g.app(b1,g.app(f,x))))
    commute_d = g.all(B,[y],g.eq(g.app(d1,g.app(h,y)),g.app(j,g.app(d,y))))
    p = g.var()
    def laws(m):
        return [g.all(Z,[p],g.eq(g.val(g.app(m,p)),g.app(h,g.val(p)))),
                g.all(A,[x],g.eq(g.app(h,g.app(b,x)),g.app(b1,g.app(f,x))))]
    body = g.implications([square,square1,commute_b,commute_d,g.eq(g.app(j,z),z1)],
                          g.mediator(g.arr(Z,Z1),laws))
    return g.binders([(A,u),(B,v),(C,w),(A1,u),(B1,v),(C1,w),
                      (b,g.arr(A,B)),(d,g.arr(B,C)),(b1,g.arr(A1,B1)),(d1,g.arr(B1,C1)),
                      (f,g.arr(A,A1)),(h,g.arr(B,B1)),(j,g.arr(C,C1)),(z,C),(z1,C1)],body)


def _exactness(g,u,v,w):
    A,B,C,b,d,zero,x,y = [g.var() for _ in range(8)]
    cycle = g.eq(g.app(d,y),zero)
    image = g.exists([(x,A)],g.eq(g.app(b,x),y))
    exact = g.all(B,[y],g.binary("iff",cycle,image))
    square = g.all(A,[x],g.eq(g.app(d,g.app(b,x)),zero))
    lift = g.all(B,[y],g.arr(cycle,image))
    return g.binders([(A,u),(B,v),(C,w),(b,g.arr(A,B)),(d,g.arr(B,C)),(zero,C)],
                      g.binary("iff",exact,g.conjunction(square,lift)))


def _contraction(g,u,v,w):
    A,B,C,b,d,h,k,add,zb,zc,x,y = [g.var() for _ in range(12)]
    square = g.all(A,[x],g.eq(g.app(d,g.app(b,x)),zc))
    zero = g.eq(g.app(k,zc),zb)
    unit = g.all(B,[y],g.eq(g.app(add,y,zb),y))
    contract = g.all(B,[y],g.eq(g.app(add,g.app(b,g.app(h,y)),g.app(k,g.app(d,y))),y))
    cycle = g.eq(g.app(d,y),zc)
    image = g.exists([(x,A)],g.eq(g.app(b,x),y))
    exact = g.all(B,[y],g.binary("iff",cycle,image))
    return g.binders([(A,u),(B,v),(C,w),(b,g.arr(A,B)),(d,g.arr(B,C)),
                      (h,g.arr(B,A)),(k,g.arr(C,B)),(add,g.arr(B,g.arr(B,B))),
                      (zb,B),(zc,C)],g.implications([square,zero,unit,contract],exact))


def _factor(g,u,v,w):
    A,Z,X,b,add,f,x,a = [g.var() for _ in range(8)]
    rel = g.boundary_relation(Z,A,b,add)
    Q = g.quotient(rel)
    invariant = g.binders([(x,Z),(a,A)],g.eq(g.app(f,g.app(add,x,g.app(b,a))),g.app(f,x)))
    def laws(m):
        return [g.all(Z,[x],g.eq(g.app(m,g.qmk(rel,x)),g.app(f,x)))]
    return g.binders([(A,u),(Z,v),(X,w),(b,g.arr(A,Z)),(add,g.arr(Z,g.arr(Z,Z))),
                      (f,g.arr(Z,X))],g.arr(invariant,g.mediator(g.arr(Q,X),laws)))


def _induced(g,u,v,w):
    A,B,Z,W,b,b1,add,add1,f,h,x,y,a = [g.var() for _ in range(13)]
    rel = g.boundary_relation(Z,A,b,add)
    rel1 = g.boundary_relation(W,B,b1,add1)
    source,target = g.quotient(rel),g.quotient(rel1)
    preserve_add = g.binders([(x,Z),(y,Z)],g.eq(g.app(f,g.app(add,x,y)),
                                              g.app(add1,g.app(f,x),g.app(f,y))))
    preserve_b = g.all(A,[a],g.eq(g.app(f,g.app(b,a)),g.app(b1,g.app(h,a))))
    def laws(m):
        return [g.all(Z,[x],g.eq(g.app(m,g.qmk(rel,x)),g.qmk(rel1,g.app(f,x))))]
    body = g.implications([preserve_add,preserve_b],g.mediator(g.arr(source,target),laws))
    return g.binders([(A,u),(B,u),(Z,v),(W,w),(b,g.arr(A,Z)),(b1,g.arr(B,W)),
                      (add,g.arr(Z,g.arr(Z,Z))),(add1,g.arr(W,g.arr(W,W))),
                      (f,g.arr(Z,W)),(h,g.arr(A,B))],body)


def _homotopy(g,u,v,w):
    Z,A,W,b,add,f,h,s,x = [g.var() for _ in range(9)]
    rel = g.boundary_relation(W,A,b,add)
    equation = g.all(Z,[x],g.eq(g.app(h,x),g.app(add,g.app(f,x),g.app(b,g.app(s,x)))))
    equal = g.all(Z,[x],g.eq(g.qmk(rel,g.app(f,x)),g.qmk(rel,g.app(h,x))))
    return g.binders([(Z,u),(A,v),(W,w),(b,g.arr(A,W)),(add,g.arr(W,g.arr(W,W))),
                      (f,g.arr(Z,W)),(h,g.arr(Z,W)),(s,g.arr(Z,A))],g.arr(equation,equal))


GENERATORS = (_cycles,_chain_map,_exactness,_contraction,_factor,_induced,_homotopy)
PROOFS = {
    "boundary_cycles": ("intro A B C b d zero hs; refine ⟨(fun x => ⟨b x,hs x⟩), "
                         "(fun _ => rfl), ?_⟩; intro n hn; funext x; apply Subtype.ext; exact hn x"),
    "chain_map": ("intro A B C A1 B1 C1 b d b1 d1 f h j z z1 hs hs1 hb hd hz; "
                  "refine ⟨(fun p => ⟨h p.val, (by rw [hd, p.property, hz])⟩), "
                  "(fun _ => rfl), hb, ?_⟩; intro n hn hb2; funext p; apply Subtype.ext; exact hn p"),
    "exactness": ("intro A B C b d zero; constructor; "
                  "· intro he; exact ⟨(fun x => (he (b x)).2 ⟨x,rfl⟩), (fun y => (he y).1)⟩; "
                  "· rintro ⟨hs,hl⟩ y; exact ⟨hl y, (by rintro ⟨x,rfl⟩; exact hs x)⟩"),
    "contracting_homotopy": ("intro A B C b d h k add zb zc hs hz hu hc y; constructor; "
                             "· intro hy; refine ⟨h y, ?_⟩; have hh := hc y; rw [hy,hz,hu] at hh; exact hh; "
                             "· rintro ⟨x,rfl⟩; exact hs x"),
    "homology_factor": ("intro A Z X b add f hi; refine ⟨Quot.lift f "
                        "(by rintro x y ⟨a,hy⟩; rw [hy,hi]), (fun _ => rfl), ?_⟩; "
                        "intro n hn; funext q; refine Quot.inductionOn q ?_; intro x; exact hn x"),
    "homology_map": ("intro A B Z W b b1 add add1 f h ha hb; refine ⟨Quot.lift "
                     "(fun x => Quot.mk _ (f x)) (by rintro x y ⟨a,hy⟩; "
                     "apply Quot.sound; exact ⟨h a, by rw [hy,ha,hb]⟩), "
                     "(fun _ => rfl), ?_⟩; intro n hn; funext q; "
                     "refine Quot.inductionOn q ?_; intro x; exact hn x"),
    "homotopy_invariance": ("intro Z A W b add f h s hs x; apply Quot.sound; exact ⟨s x,hs x⟩"),
}
# Use single proof terms for the two implication directions, avoiding bullets.
PROOFS["exactness"] = (
    "intro A B C b d zero; exact ⟨(fun he => ⟨(fun x => (he (b x)).2 ⟨x,rfl⟩), "
    "(fun y => (he y).1)⟩), (fun hs y => ⟨hs.2 y, (by rintro ⟨x,rfl⟩; exact hs.1 x)⟩)⟩")
PROOFS["contracting_homotopy"] = (
    "intro A B C b d h k add zb zc hs hz hu hc y; "
    "exact ⟨(fun hy => ⟨h y, by have hh := hc y; rw [hy,hz,hu] at hh; exact hh⟩), "
    "(by rintro ⟨x,rfl⟩; exact hs x)⟩")
PROOFS["homology_factor"] = (
    "intro A Z X b add f hi; refine ⟨Quot.lift f "
    "(by rintro x y ⟨a,hy⟩; rw [hy]; exact (hi x a).symm), (fun _ => rfl), ?_⟩; "
    "intro n hn; funext q; refine Quot.inductionOn q ?_; intro x; exact hn x")


def goal(kind,levels):
    cat._levels(levels)
    if kind not in KINDS:
        raise ValueError("unknown homological construction")
    g = Builder()
    uvw = [g.node("type",level=n) for n in levels]
    return g.finish(GENERATORS[KINDS.index(kind)](g,*uvw))


def recipe(kind,levels):
    goal(kind,levels)
    return {"kind":"kernel_compose","rule":"homological_structure",
            "construction":kind,"levels":levels}


def proof(graph,kind,levels):
    if graph != goal(kind,levels):
        raise ValueError("homological recipe targets a different exact graph")
    return PROOFS[kind]


def admit(memory,kind,levels):
    return c.admit(memory,goal(kind,levels),recipe(kind,levels))


class HomologicalLab:
    """Durable homological schema frontier."""
    def __init__(self,path,memory):
        self.memory = memory
        self.db = sqlite3.connect(path,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS homological_task(
            seq INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT NOT NULL,levels TEXT NOT NULL,
            state TEXT NOT NULL DEFAULT 'pending',turns INTEGER NOT NULL DEFAULT 0,
            proof TEXT,UNIQUE(kind,levels));
        CREATE TABLE IF NOT EXISTS homological_cursor(
            id INTEGER PRIMARY KEY CHECK(id=1),levels TEXT NOT NULL,
            kind INTEGER NOT NULL,phase INTEGER NOT NULL);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO homological_cursor VALUES (1,'[0,0,0]',0,0)")

    def close(self):
        self.db.close()

    def _schedule(self,kind,levels):
        goal(kind,levels)
        self.db.execute("INSERT OR IGNORE INTO homological_task(kind,levels) VALUES (?,?)",
                        (kind,tm._json(levels)))

    def schedule(self,levels):
        cat._levels(levels)
        with self.db:
            for kind in KINDS:
                self._schedule(kind,levels)

    def _expand(self):
        raw,index = self.db.execute("SELECT levels,kind FROM homological_cursor WHERE id=1").fetchone()
        levels = json.loads(raw)
        kind = KINDS[index]
        with self.db:
            self._schedule(kind,levels)
            nxt = index+1
            cursor = levels
            if nxt == len(KINDS):
                cursor,nxt = u.next_levels(levels),0
            self.db.execute("UPDATE homological_cursor SET levels=?,kind=? WHERE id=1",
                            (tm._json(cursor),nxt))
        return {"status":"proposed","construction":kind,"levels":levels}

    def result(self,kind,levels):
        expected = goal(kind,levels)
        row = self.db.execute("SELECT state,proof FROM homological_task WHERE kind=? AND levels=?",
                              (kind,tm._json(levels))).fetchone()
        if row is None or row[0]!="proved":
            return None
        item = self.memory.replay(row[1])
        if item["record"]["profile"]!=tm.MATHLIB_PROFILE or item["evidence"]["id"]!=ml.contract(expected)["id"]:
            raise ValueError("homological result proof mismatch")
        return row[1]

    def _work(self):
        row = self.db.execute("SELECT seq,kind,levels FROM homological_task WHERE state='pending' ORDER BY turns+seq,seq LIMIT 1").fetchone()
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
            self.db.execute("UPDATE homological_task SET state=?,turns=turns+1,proof=? WHERE seq=?",
                            (state,rid,seq))
        return {"status":state,"construction":kind,"levels":levels,"proof":rid}

    def step(self):
        phase = self.db.execute("SELECT phase FROM homological_cursor WHERE id=1").fetchone()[0]
        event = (self._work() or self._expand()) if phase else self._expand()
        with self.db:
            self.db.execute("UPDATE homological_cursor SET phase=? WHERE id=1",(1-phase,))
        return event
