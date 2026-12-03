"""Exact universal constructions in Type, with a persistent level frontier.

Every candidate has a closed UMIR proposition and a fixed proof template.
No arbitrary source code, asserted evidence or new axioms are accepted.
"""
import json
import sqlite3

from remetheon.memory import kernel_category_discovery as cat
from remetheon.memory import kernel_composition as c
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm

KINDS = ("equalizer", "pullback", "diagram_limit", "coequalizer",
         "pushout", "diagram_colimit", "currying", "yoneda_element")


class Builder(cat.Builder):
    def lam(self, v, domain, body):
        return self.bind("lambda", v, domain, body)

    def exists(self, pairs, body):
        return self.binders(pairs, body, op="exists")

    def val(self, p):
        return self.app(self.const("Subtype.val"), p)

    def subtype(self, v, domain, predicate):
        return self.app(self.const("Subtype"), self.lam(v, domain, predicate))

    def unique(self, domain, witness, law):
        n = self.var()
        return self.binders([(n,domain)], self.implications(law(n), self.eq(n,witness)))

    def mediator(self, domain, law):
        m = self.var()
        return self.exists([(m,domain)], self.conjunction(*law(m),self.unique(domain,m,law)))


def _equalizer(g,u,v,w):
    X,A,B,f,h,k,x,a = [g.var() for _ in range(8)]
    E = g.subtype(a,A,g.eq(g.app(f,a),g.app(h,a)))
    guard = g.all(X,[x],g.eq(g.app(f,g.app(k,x)),g.app(h,g.app(k,x))))
    def law(m):
        return [g.all(X,[x],g.eq(g.val(g.app(m,x)),g.app(k,x)))]
    body = g.arr(guard,g.mediator(g.arr(X,E),law))
    return g.binders([(X,u),(A,v),(B,w),(f,g.arr(A,B)),
                      (h,g.arr(A,B)),(k,g.arr(X,A))],body)


def _pullback(g,u,v,w):
    X,A,B,C,f,h,k,l,p,x = [g.var() for _ in range(10)]
    P = g.subtype(p,g.prod(A,B),g.eq(g.app(f,g.fst(p)),g.app(h,g.snd(p))))
    guard = g.all(X,[x],g.eq(g.app(f,g.app(k,x)),g.app(h,g.app(l,x))))
    def law(m):
        return [g.all(X,[x],g.eq(g.fst(g.val(g.app(m,x))),g.app(k,x))),
                g.all(X,[x],g.eq(g.snd(g.val(g.app(m,x))),g.app(l,x)))]
    body = g.arr(guard,g.mediator(g.arr(X,P),law))
    return g.binders([(X,u),(A,v),(B,w),(C,u),(f,g.arr(A,C)),
                      (h,g.arr(B,C)),(k,g.arr(X,A)),(l,g.arr(X,B))],body)


def _diagram(g,u,v,w,colimit):
    X,I,H,A,F,h = [g.var() for _ in range(6)]
    i,j,a,x,y,s,t = [g.var() for _ in range(7)]
    ai,aj = g.app(A,i),g.app(A,j)
    edge = g.app(H,i,j)
    move = lambda z:g.app(F,i,j,a,z)
    family = g.binders([(i,I)],g.arr(ai,X) if colimit else g.arr(X,ai))
    action = g.binders([(i,I),(j,I)],g.arr(edge,g.arr(ai,aj)))
    prefix = [(X,u),(I,v),(H,g.arr(I,g.arr(I,w))),(A,g.arr(I,w)),
              (F,action),(h,family)]
    if colimit:
        sigma = g.app(g.const("Sigma"),A)
        def point(index,value):
            return g.binary("ascribe",g.app(g.const("Sigma.mk"),index,value),sigma)
        rel = g.lam(s,sigma,g.lam(t,sigma,g.exists(
            [(i,I),(j,I),(a,edge),(y,ai)],
            g.conjunction(g.eq(s,point(i,y)),g.eq(t,point(j,move(y)))))))
        Q = g.app(g.const("Quot"),rel)
        guard = g.binders([(i,I),(j,I),(a,edge),(y,ai)],
                          g.eq(g.app(h,i,y),g.app(h,j,move(y))))
        def law(m):
            q = g.app(g.const("Quot.mk"),rel,point(i,y))
            return [g.binders([(i,I),(y,ai)],g.eq(g.app(m,q),g.app(h,i,y)))]
        body = g.arr(guard,g.mediator(g.arr(Q,X),law))
    else:
        section = g.binders([(i,I)],ai)
        compatible = g.binders([(i,I),(j,I),(a,edge)],
                                g.eq(move(g.app(s,i)),g.app(s,j)))
        L = g.subtype(s,section,compatible)
        guard = g.binders([(i,I),(j,I),(a,edge),(x,X)],
                          g.eq(move(g.app(h,i,x)),g.app(h,j,x)))
        def law(m):
            return [g.binders([(i,I),(x,X)],g.eq(g.app(g.val(g.app(m,x)),i),g.app(h,i,x)))]
        body = g.arr(guard,g.mediator(g.arr(X,L),law))
    return g.binders(prefix,body)


def _quotient(g,u,v,w,pushout):
    X,A,B,C,f,h,k,l,x,y,z = [g.var() for _ in range(11)]
    if pushout:
        S = g.app(g.const("Sum"),B,C)
        left = lambda a:g.app(g.const("Sum.inl"),a)
        right = lambda a:g.app(g.const("Sum.inr"),a)
        # The relation joins the two inclusions of each common-source image.
        lhs = left(g.app(f,x))
        rhs = right(g.app(h,x))
        guard = g.all(A,[x],g.eq(g.app(k,g.app(f,x)),g.app(l,g.app(h,x))))
        prefix = [(X,u),(A,v),(B,w),(C,u),(f,g.arr(A,B)),
                  (h,g.arr(A,C)),(k,g.arr(B,X)),(l,g.arr(C,X))]
    else:
        S = B
        lhs,rhs = g.app(f,x),g.app(h,x)
        guard = g.all(A,[x],g.eq(g.app(k,lhs),g.app(k,rhs)))
        prefix = [(X,u),(A,v),(B,w),(f,g.arr(A,B)),(h,g.arr(A,B)),(k,g.arr(B,X))]
    rel = g.lam(y,S,g.lam(z,S,g.exists([(x,A)],
                g.conjunction(g.eq(y,lhs),g.eq(z,rhs)))))
    Q = g.app(g.const("Quot"),rel)
    mk = lambda a:g.app(g.const("Quot.mk"),rel,a)
    def law(m):
        if pushout:
            return [g.all(B,[y],g.eq(g.app(m,mk(left(y))),g.app(k,y))),
                    g.all(C,[z],g.eq(g.app(m,mk(right(z))),g.app(l,z)))]
        return [g.all(B,[y],g.eq(g.app(m,mk(y)),g.app(k,y)))]
    return g.binders(prefix,g.arr(guard,g.mediator(g.arr(Q,X),law)))


def _currying(g,u,v,w):
    A,B,C,f,h,curry,uncurry = [g.var() for _ in range(7)]
    L,R = g.arr(g.prod(A,B),C),g.arr(A,g.arr(B,C))
    left = g.all(L,[f],g.eq(g.app(uncurry,g.app(curry,f)),f))
    right = g.all(R,[h],g.eq(g.app(curry,g.app(uncurry,h)),h))
    body = g.exists([(curry,g.arr(L,R)),(uncurry,g.arr(R,L))],g.conjunction(left,right))
    return g.binders([(A,u),(B,v),(C,w)],body)


def _yoneda(g,u,v,w):
    # Element form of covariant Yoneda: Nat(Hom(a,-), F) corresponds to F(a).
    # Only the identity and composition equations actually used are assumed.
    I,H,identity,comp,A,F,a,b,d,e,p,q,x,y = [g.var() for _ in range(14)]
    hom = lambda s,t:g.app(H,s,t)
    obj = lambda i:g.app(A,i)
    ident = lambda i:g.app(identity,i)
    compose = lambda i,j,k,f,h:g.app(comp,i,j,k,f,h)
    act = lambda i,j,f,z:g.app(F,i,j,f,z)
    it = g.binders([(b,I)],hom(b,b))
    ct = g.binders([(b,I),(d,I),(e,I)],g.arr(hom(b,d),g.arr(hom(d,e),hom(b,e))))
    ft = g.binders([(b,I),(d,I)],g.arr(hom(b,d),g.arr(obj(b),obj(d))))
    hid = g.binders([(b,I),(d,I),(p,hom(b,d))],g.eq(compose(b,b,d,ident(b),p),p))
    fid = g.binders([(b,I),(x,obj(b))],g.eq(act(b,b,ident(b),x),x))
    fc = g.binders([(b,I),(d,I),(e,I),(p,hom(b,d)),(q,hom(d,e)),(x,obj(b))],
                   g.eq(act(b,e,compose(b,d,e,p,q),x),act(d,e,q,act(b,d,p,x))))
    nt = g.binders([(b,I)],g.arr(hom(a,b),obj(b)))
    def law(n):
        natural = g.binders([(b,I),(d,I),(p,hom(a,b)),(q,hom(b,d))],
                     g.eq(act(b,d,q,g.app(n,b,p)),g.app(n,d,compose(a,b,d,p,q))))
        return [natural,g.eq(g.app(n,a,ident(a)),y)]
    body = g.implications([hid,fid,fc],g.binders([(a,I),(y,obj(a))],g.mediator(nt,law)))
    return g.binders([(I,u),(H,g.arr(I,g.arr(I,v))),(identity,it),(comp,ct),
                      (A,g.arr(I,w)),(F,ft)],body)


def goal(kind,levels):
    cat._levels(levels)
    if kind not in KINDS:
        raise ValueError("unknown universal structure construction")
    g = Builder()
    u,v,w = [g.node("type",level=n) for n in levels]
    if kind == "equalizer":
        root = _equalizer(g,u,v,w)
    elif kind == "pullback":
        root = _pullback(g,u,v,w)
    elif kind in ("diagram_limit","diagram_colimit"):
        root = _diagram(g,u,v,w,kind=="diagram_colimit")
    elif kind in ("coequalizer","pushout"):
        root = _quotient(g,u,v,w,kind=="pushout")
    elif kind == "currying":
        root = _currying(g,u,v,w)
    else:
        root = _yoneda(g,u,v,w)
    return g.finish(root)


# Single-line templates work at top level and in composed dependencies.
PROOFS = {
    "equalizer": ("intro X A B f h k hc; refine ⟨fun x => ⟨k x,hc x⟩, "
                  "(fun _ => rfl), ?_⟩; intro n hn; funext x; apply Subtype.ext; exact hn x"),
    "pullback": ("intro X A B C f h k l hc; refine ⟨fun x => ⟨(k x,l x),hc x⟩, "
                 "(fun _ => rfl), (fun _ => rfl), ?_⟩; intro n hn1 hn2; funext x; "
                 "apply Subtype.ext; exact Prod.ext (hn1 x) (hn2 x)"),
    "diagram_limit": ("intro X I H A F h hc; refine ⟨fun x => ⟨fun i => h i x,"
                      "fun i j a => hc i j a x⟩, (fun _ _ => rfl), ?_⟩; "
                      "intro n hn; funext x; apply Subtype.ext; funext i; exact hn i x"),
    "coequalizer": ("intro X A B f h k hc; refine ⟨Quot.lift k "
                    "(by rintro _ _ ⟨x,rfl,rfl⟩; exact hc x), (fun _ => rfl), ?_⟩; "
                    "intro n hn; funext q; refine Quot.inductionOn q ?_; intro y; exact hn y"),
    "pushout": ("intro X A B C f h k l hc; refine ⟨Quot.lift (Sum.elim k l) "
                "(by rintro _ _ ⟨x,rfl,rfl⟩; exact hc x), (fun _ => rfl), "
                "(fun _ => rfl), ?_⟩; intro n hn1 hn2; funext q; "
                "refine Quot.inductionOn q ?_; intro y; cases y <;> first | exact hn1 _ | exact hn2 _"),
    "diagram_colimit": ("intro X I H A F h hc; refine ⟨Quot.lift (fun s : Sigma A => h s.1 s.2) "
                       "(by rintro _ _ ⟨i,j,a,x,rfl,rfl⟩; exact hc i j a x), "
                       "(fun _ _ => rfl), ?_⟩; intro n hn; funext q; "
                       "refine Quot.inductionOn q ?_; rintro ⟨i,x⟩; exact hn i x"),
    "currying": ("intro A B C; exact ⟨(fun f a b => f (a,b)), "
                 "(fun h p => h p.1 p.2), "
                 "(fun f => funext (fun p => by cases p; rfl)), (fun h => rfl)⟩"),
    "yoneda_element": ("intro I H identity comp A F hid fid fc a y; "
                       "refine ⟨fun b p => F a b p y, (fun b d p q => (fc a b d p q y).symm), "
                       "fid a y, ?_⟩; intro n hn he; funext b p; "
                       "have hh := hn a b (identity a) p; rw [hid a b p, he] at hh; exact hh.symm"),
}


def proof(graph,kind,levels):
    if graph != goal(kind,levels):
        raise ValueError("universal structure recipe targets a different exact graph")
    return PROOFS[kind]


def recipe(kind,levels):
    goal(kind,levels)
    return {"kind":"kernel_compose","rule":"universal_structure",
            "construction":kind,"levels":levels}


def admit(memory,kind,levels):
    return c.admit(memory,goal(kind,levels),recipe(kind,levels))


def next_levels(levels):
    """Enumerate all triples by increasing sum, with a direct resumable cursor."""
    a,b,d = cat._levels(levels)
    height = a+b+d
    if d:
        return [a,b+1,d-1]
    if a < height:
        return [a+1,0,height-a-1]
    return [0,0,height+1]


class UniversalLab:
    """One expansion and one age/attempt-prioritized proof attempt per cycle."""
    def __init__(self,path,memory):
        self.memory = memory
        self.db = sqlite3.connect(path,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS universal_task(
            seq INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT NOT NULL,levels TEXT NOT NULL,
            state TEXT NOT NULL DEFAULT 'pending',turns INTEGER NOT NULL DEFAULT 0,
            proof TEXT,UNIQUE(kind,levels));
        CREATE TABLE IF NOT EXISTS universal_cursor(
            id INTEGER PRIMARY KEY CHECK(id=1),levels TEXT NOT NULL,
            kind INTEGER NOT NULL,phase INTEGER NOT NULL);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO universal_cursor VALUES (1,'[0,0,0]',0,0)")

    def close(self):
        self.db.close()

    def _schedule(self,kind,levels):
        goal(kind,levels)
        self.db.execute("INSERT OR IGNORE INTO universal_task(kind,levels) VALUES (?,?)",
                        (kind,tm._json(levels)))

    def schedule(self,levels):
        cat._levels(levels)
        with self.db:
            for kind in KINDS:
                self._schedule(kind,levels)

    def _expand(self):
        raw,index = self.db.execute("SELECT levels,kind FROM universal_cursor WHERE id=1").fetchone()
        levels = json.loads(raw)
        kind = KINDS[index]
        with self.db:
            self._schedule(kind,levels)
            nxt = index+1
            cursor = levels
            if nxt == len(KINDS):
                cursor,nxt = next_levels(levels),0
            self.db.execute("UPDATE universal_cursor SET levels=?,kind=? WHERE id=1",
                            (tm._json(cursor),nxt))
        return {"status":"proposed","construction":kind,"levels":levels}

    def result(self,kind,levels):
        expected = goal(kind,levels)
        row = self.db.execute("SELECT state,proof FROM universal_task WHERE kind=? AND levels=?",
                              (kind,tm._json(levels))).fetchone()
        if row is None or row[0]!="proved":
            return None
        item = self.memory.replay(row[1])
        if item["record"]["profile"]!=tm.MATHLIB_PROFILE or item["evidence"]["id"]!=ml.contract(expected)["id"]:
            raise ValueError("universal structure proof mismatch")
        return row[1]

    def _work(self):
        row = self.db.execute("SELECT seq,kind,levels FROM universal_task WHERE state='pending' ORDER BY turns+seq,seq LIMIT 1").fetchone()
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
            self.db.execute("UPDATE universal_task SET state=?,turns=turns+1,proof=? WHERE seq=?",
                            (state,rid,seq))
        return {"status":state,"construction":kind,"levels":levels,"proof":rid}

    def step(self):
        phase = self.db.execute("SELECT phase FROM universal_cursor WHERE id=1").fetchone()[0]
        event = (self._work() or self._expand()) if phase else self._expand()
        with self.db:
            self.db.execute("UPDATE universal_cursor SET phase=? WHERE id=1",(1-phase,))
        return event
