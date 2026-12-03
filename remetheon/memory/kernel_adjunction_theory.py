"""Finite adjunctions, induced monads/comonads and functor categories.

Finite enumerators suggest witnesses; exact quantified propositions and
dependency-bound Lean replay are the only theorem-admission authority.
"""
import json
import sqlite3
from itertools import product

from remetheon.memory import kernel_categorical_theory as cat
from remetheon.memory import kernel_yoneda_theory as yoneda
from remetheon.memory import kernel_algebraic_hierarchy as hierarchy
from remetheon.memory import kernel_composition as c
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm
from mathos.research import finite_categories as fc


def adjunction_parts(source,target,left,right,unit,counit):
    gf = fc.compose(source,target,source,left,right)
    fg = fc.compose(target,source,target,right,left)
    return [("functor",[source,target,left]),("functor",[target,source,right]),
            ("natural",[source,source,fc.identity(source),gf,unit]),
            ("natural",[target,target,fg,fc.identity(target),counit])]


def adjunction_goal(source,target,left,right,unit,counit):
    parts = adjunction_parts(source,target,left,right,unit,counit)
    for kind,args in parts:
        cat.goal(kind,args)
    g = cat.Graph()
    a,b = cat.Tables(g,source),cat.Tables(g,target)
    l,r = cat.Maps(g,left,b),cat.Maps(g,right,a)
    u = g.table(unit["components"],a.m)
    v = g.table(counit["components"],b.m)
    eta = lambda x:g.app(u,x)
    eps = lambda y:g.app(v,y)
    def triangle_l(x):
        return g.eq(b.comp(eps(l.obj(x)),l.arr(eta(x))),b.identity(l.obj(x)))
    def triangle_r(y):
        return g.eq(a.comp(r.arr(eps(y)),eta(r.obj(y))),a.identity(r.obj(y)))
    return g.finish(g.conjunction([g.quantify(a.n,triangle_l),g.quantify(b.n,triangle_r)]))


def discover_adjunctions(source,target):
    source,target = fc.checked(source),fc.checked(target)
    for l in fc.discover_functors(source,target):
        for r in fc.discover_functors(target,source):
            gf = fc.compose(source,target,source,l,r)
            fg = fc.compose(target,source,target,r,l)
            for eta in fc.discover_natural(source,source,fc.identity(source),gf):
                for eps in fc.discover_natural(target,target,fg,fc.identity(target)):
                    a,b = source,target
                    if not all(b["comp"][eps["components"][l["objects"][x]]][l["arrows"][eta["components"][x]]]
                               ==b["identities"][l["objects"][x]] for x in range(a["objects"])):
                        continue
                    if not all(a["comp"][r["arrows"][eps["components"][y]]][eta["components"][r["objects"][y]]]
                               ==a["identities"][r["objects"][y]] for y in range(b["objects"])):
                        continue
                    yield [source,target,l,r,eta,eps]


def induced(subject,dual):
    """Construct the endofunctor and natural structure maps from adjunction data."""
    if type(dual) is not bool or type(subject) is not list or len(subject)!=6:
        raise ValueError("invalid induced construction")
    a,b,l,r,eta,eps = subject
    adjunction_parts(*subject)
    if not dual:
        t = fc.compose(a,b,a,l,r)
        tt = fc.compose(a,a,a,t,t)
        mu = [r["arrows"][eps["components"][l["objects"][x]]] for x in range(a["objects"])]
        multiplication = fc.natural(a,a,tt,t,mu)
        return a,t,eta,multiplication
    t = fc.compose(b,a,b,r,l)
    tt = fc.compose(b,b,b,t,t)
    delta = [l["arrows"][eta["components"][r["objects"][x]]] for x in range(b["objects"])]
    comultiplication = fc.natural(b,b,t,tt,delta)
    return b,t,eps,comultiplication


def monad_parts(subject,dual):
    a,t,u,m = induced(subject,dual)
    tt = fc.compose(a,a,a,t,t)
    identity = fc.identity(a)
    return [("adjunction",subject),
            ("natural",[a,a,t,identity,u] if dual else [a,a,identity,t,u]),
            ("natural",[a,a,t,tt,m] if dual else [a,a,tt,t,m])]


def monad_goal(subject,dual):
    a,t,u,m = induced(subject,dual)
    g = cat.Graph()
    a = cat.Tables(g,a)
    t = cat.Maps(g,t,a)
    u,m = g.table(u["components"],a.m),g.table(m["components"],a.m)
    unit = lambda x:g.app(u,x)
    mult = lambda x:g.app(m,x)
    def laws(x):
        tx = t.obj(x)
        if dual:
            left = a.comp(t.arr(unit(x)),mult(x))
            right = a.comp(unit(tx),mult(x))
            assoc1 = a.comp(t.arr(mult(x)),mult(x))
            assoc2 = a.comp(mult(tx),mult(x))
        else:
            left = a.comp(mult(x),t.arr(unit(x)))
            right = a.comp(mult(x),unit(tx))
            assoc1 = a.comp(mult(x),t.arr(mult(x)))
            assoc2 = a.comp(mult(x),mult(tx))
        return g.conjunction([g.eq(left,a.identity(tx)),g.eq(right,a.identity(tx)),g.eq(assoc1,assoc2)])
    return g.finish(g.quantify(a.n,laws))


def vertical(source,target,f,h,j,alpha,beta):
    if not fc.verify_natural(source,target,f,h,alpha) or not fc.verify_natural(source,target,h,j,beta):
        raise ValueError("noncomposable natural transformations")
    m = target["comp"]
    return fc.natural(source,target,f,j,[m[y][x] for x,y in zip(alpha["components"],beta["components"])])


def functor_category(source,target):
    """Full finite category of every functor and every natural transformation."""
    source,target = fc.checked(source),fc.checked(target)
    objects = list(fc.discover_functors(source,target))
    arrows,components,index = [],[],{}
    for i,f in enumerate(objects):
        for j,h in enumerate(objects):
            for n in fc.discover_natural(source,target,f,h):
                index[i,j,tuple(n["components"])] = len(arrows)
                arrows.append([i,j])
                components.append(n)
    ids = [index[i,i,tuple(target["identities"][x] for x in f["objects"])] for i,f in enumerate(objects)]
    rows = []
    for j,(v,w) in enumerate(arrows):
        row = []
        for i,(u,t) in enumerate(arrows):
            if t!=v:
                row.append(None)
            else:
                n = vertical(source,target,objects[u],objects[t],objects[w],components[i],components[j])
                row.append(index[u,w,tuple(n["components"])])
        rows.append(row)
    return {"objects":objects,"components":components,"category":fc.checked(fc.category(len(objects),arrows,ids,rows))}


def _functor_category_parts(source,target,packet):
    # Recompute the enumeration; the finite category theorem alone does not
    # formally establish fullness. Every object/arrow witness also replays.
    if packet!=functor_category(source,target):
        raise ValueError("functor category packet mismatch")
    objects = packet["objects"]
    parts = [("category",[source]),("category",[target]),("category",[packet["category"]])]
    parts.extend(("functor",[source,target,f]) for f in objects)
    parts.extend(("natural",[source,target,objects[i],objects[j],n])
                 for (i,j),n in zip(packet["category"]["arrows"],packet["components"]))
    return parts


def requirements(kind,subject):
    if type(subject) is not list:
        raise ValueError("data-only subject list required")
    if kind=="adjunction" and len(subject)==6:
        return adjunction_parts(*subject)
    if kind in ("monad","comonad") and len(subject)==6:
        return monad_parts(subject,kind=="comonad")
    if kind=="functor_category" and len(subject)==3:
        return _functor_category_parts(*subject)
    raise ValueError("unknown categorical construction")


def _goal(key,args):
    if key in ("category","functor","natural","equivalence","universal"):
        return cat.goal(key,args)
    return goal(key,args)


def goal(kind,subject):
    parts = requirements(kind,subject)
    if kind=="adjunction":
        return adjunction_goal(*subject)
    if kind in ("monad","comonad"):
        return monad_goal(subject,kind=="comonad")
    return hierarchy.conjunction([_goal(key,args) for key,args in parts])


def proof(graph,kind,subject,ids,names,bodies):
    parts = requirements(kind,subject)
    if graph!=goal(kind,subject) or len(ids)!=len(parts):
        raise ValueError("categorical construction goal or dependency arity mismatch")
    for rid,(key,args) in zip(ids,parts):
        if bodies[rid]["graph"]!=_goal(key,args):
            raise ValueError("categorical construction dependency mismatch")
    if kind=="functor_category":
        term = names[ids[-1]]
        for rid in reversed(ids[:-1]):
            term = "(And.intro "+names[rid]+" "+term+")"
        return "exact "+term
    return cat.FINITE_TACTIC


def recipe(kind,subject,ids):
    return {"kind":"kernel_compose","rule":"adjunction_finite","task":kind,
            "subject":subject,"arguments":ids}


def admit(memory,kind,subject):
    memo = {}
    def visit(key,args):
        sig = tm._digest({"kind":key,"subject":args})
        if sig not in memo:
            if key in ("category","functor","natural","equivalence","universal"):
                memo[sig] = cat.admit(memory,key,args)
            else:
                deps = [visit(k,a) for k,a in requirements(key,args)]
                memo[sig] = c.admit(memory,goal(key,args),recipe(key,args,deps))
        return memo[sig]
    return visit(kind,subject)


class AdjunctionLab:
    """Persistent exploration over categories independently admitted by CategoryLab."""
    KINDS = ("adjunction","monad","comonad","functor_category")
    def __init__(self,path,categories):
        self.categories = categories
        self.memory = categories.memory
        self.db = sqlite3.connect(path,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS adjunction_pair(
          seq INTEGER PRIMARY KEY AUTOINCREMENT,source TEXT NOT NULL,target TEXT NOT NULL,kind TEXT NOT NULL,
          cursor TEXT NOT NULL DEFAULT '0',turns INTEGER NOT NULL DEFAULT 0,state TEXT NOT NULL DEFAULT 'pending',
          UNIQUE(source,target,kind));
        CREATE TABLE IF NOT EXISTS adjunction_result(
          id TEXT PRIMARY KEY,body TEXT NOT NULL,proof TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS yoneda_task(
          seq INTEGER PRIMARY KEY AUTOINCREMENT,body TEXT NOT NULL UNIQUE,
          state TEXT NOT NULL DEFAULT 'pending',turns INTEGER NOT NULL DEFAULT 0,proof TEXT);
        CREATE TABLE IF NOT EXISTS adjunction_clock(
          id INTEGER PRIMARY KEY CHECK(id=1),phase INTEGER NOT NULL);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO adjunction_clock VALUES (1,0)")
            for kind in yoneda.KINDS:
                self.propose_yoneda(kind)

    def close(self):
        self.db.close()

    def register(self,kind,subject):
        rid = admit(self.memory,kind,subject)
        body = {"kind":kind,"subject":subject}
        sig = tm._digest(body)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO adjunction_result VALUES (?,?,?)",
                            (sig,tm._json(body),rid))
        return sig

    def result(self,sig):
        row = self.db.execute("SELECT body,proof FROM adjunction_result WHERE id=?",(tm._id(sig),)).fetchone()
        if row is None:
            raise ValueError("unknown adjunction result")
        body = json.loads(row[0])
        if tm._digest(body)!=sig:
            raise ValueError("adjunction result identity mismatch")
        item = self.memory.replay(row[1])
        expected = yoneda.goal(*body["subject"]) if body["kind"]=="yoneda" else goal(body["kind"],body["subject"])
        if item["record"]["profile"]!=tm.MATHLIB_PROFILE or item["evidence"]["id"]!=ml.contract(expected)["id"]:
            raise ValueError("adjunction result proof mismatch")
        return item

    def propose_yoneda(self,kind,object_level=0,hom_level=0,value_level=0):
        subject = [kind,object_level,hom_level,value_level]
        yoneda.goal(*subject)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO yoneda_task(body) VALUES (?)",(tm._json(subject),))
        return tm._digest({"kind":"yoneda","subject":subject})

    def _yoneda(self):
        row = self.db.execute("""SELECT seq,body FROM yoneda_task WHERE state='pending'
                                ORDER BY turns,seq LIMIT 1""").fetchone()
        if row is None:
            return None
        seq,raw = row
        subject = json.loads(raw)
        sig,rid = None,None
        try:
            rid = yoneda.admit(self.memory,*subject)
            body = {"kind":"yoneda","subject":subject}
            sig = tm._digest(body)
            with self.db:
                self.db.execute("INSERT OR IGNORE INTO adjunction_result VALUES (?,?,?)",
                                (sig,tm._json(body),rid))
            state,status = "proved","kernel_checked"
        except tm.ReplayFailure as exc:
            status = exc.report.get("status","rejected")
            state = "pending" if status in ("deferred","unavailable") else "unresolved"
        except ValueError:
            state,status = "unresolved","unresolved"
        with self.db:
            self.db.execute("UPDATE yoneda_task SET state=?,turns=turns+1,proof=? WHERE seq=?",
                            (state,rid,seq))
        return {"status":status,"kind":"yoneda","subject":subject,"result":sig}

    def _expand(self):
        for a,b in self.categories.db.execute("""SELECT a.id,b.id FROM categorical_category a
             CROSS JOIN categorical_category b ORDER BY max(a.seq,b.seq),a.seq,b.seq"""):
            for kind in self.KINDS:
                with self.db:
                    cur = self.db.execute("INSERT OR IGNORE INTO adjunction_pair(source,target,kind) VALUES (?,?,?)",
                                          (a,b,kind))
                if cur.rowcount:
                    return {"status":"pair_proposed","kind":kind,"source":a,"target":b}
        return None

    def _work(self):
        row = self.db.execute("""SELECT seq,source,target,kind,cursor FROM adjunction_pair
                              WHERE state='pending' ORDER BY turns,seq LIMIT 1""").fetchone()
        if row is None:
            return None
        seq,a,b,kind,raw = row
        cursor = int(raw)
        if cursor<0:
            raise ValueError("invalid adjunction cursor")
        state,sig,candidate = "pending",None,None
        try:
            source,target = self.categories.category(a),self.categories.category(b)
            if kind=="functor_category":
                if cursor==0:
                    candidate = [source,target,functor_category(source,target)]
            else:
                candidate = next((v for i,v in enumerate(discover_adjunctions(source,target)) if i==cursor),None)
            if candidate is None:
                state,status = "exhausted","exhausted"
            else:
                sig = self.register(kind,candidate)
                cursor += 1
                status = "kernel_checked"
        except tm.ReplayFailure as exc:
            status = exc.report.get("status","rejected")
            if status not in ("deferred","unavailable"):
                if candidate is None:
                    state = "unresolved"
                else:
                    cursor += 1
        except ValueError:
            state,status = "unresolved","unresolved"
        with self.db:
            self.db.execute("UPDATE adjunction_pair SET cursor=?,turns=turns+1,state=? WHERE seq=?",
                            (str(cursor),state,seq))
        return {"status":status,"kind":kind,"source":a,"target":b,"result":sig}

    def step(self):
        phase = self.db.execute("SELECT phase FROM adjunction_clock WHERE id=1").fetchone()[0]
        methods = (self._expand,self._work,self._yoneda)
        event = methods[phase]()
        with self.db:
            self.db.execute("UPDATE adjunction_clock SET phase=? WHERE id=1",((phase+1)%len(methods),))
        return event or {"status":"idle"}
