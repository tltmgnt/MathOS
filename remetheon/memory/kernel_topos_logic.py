"""Finite universal-property synthesis and Heyting logic with exact replay.

The finite enumerators propose witnesses, never trusted proof flags.
All propositions retain the actual category/operation tables in UMIR.
"""
import json
import sqlite3
from itertools import product

from remetheon.memory import kernel_categorical_theory as cat
from remetheon.memory import kernel_heyting_logic as logic
from remetheon.memory import kernel_algebraic_hierarchy as hierarchy
from remetheon.memory import kernel_composition as c
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm
from mathos.research import finite_categories as fc


def _exists(g,n,body):
    x = g.var()
    return g.bind("exists",x,g.fin(n),body(g.val(x)))


def _unique(g,n,predicate):
    def witness(x):
        return g.conjunction([predicate(x),g.quantify(n,lambda y:g.implies(predicate(y),g.eq(y,x)))])
    return _exists(g,n,witness)


def _typed(g,t,f,x,y):
    return g.conjunction([g.lt(f,g.number(t.m)),g.eq(t.src(f),x),g.eq(t.dst(f),y)])


def _product_subject(ambient,x,y,witness):
    if type(witness) is not list or len(witness)!=3:
        raise ValueError("product witness must be [apex,left,right]")
    d,f = cat.discrete_diagram(ambient,[x,y])
    return [d,ambient,f,witness[0],witness[1:],False]


def _products_for(ambient,a,products):
    cat._indices([a],1,ambient["objects"])
    if type(products) is not list or len(products)!=ambient["objects"]:
        raise ValueError("one product witness for every object required")
    return [_product_subject(ambient,x,a,p) for x,p in enumerate(products)]


def exponential_parts(ambient,a,b,e,ev,products):
    cat._category(ambient)
    cat._indices([a,b,e],3,ambient["objects"])
    cat._indices([ev],1,len(ambient["arrows"]))
    return [("universal",p) for p in _products_for(ambient,a,products)]


def exponential_goal(ambient,a,b,e,ev,products):
    """For each X, every X×A -> B has a unique transpose X -> E."""
    exponential_parts(ambient,a,b,e,ev,products)
    g = cat.Graph()
    t = cat.Tables(g,ambient)
    p,l,r = [g.table([row[i] for row in products],t.m if i else t.n) for i in range(3)]
    apex,left,right = lambda x:g.app(p,x),lambda x:g.app(l,x),lambda x:g.app(r,x)
    E,B,ev = map(g.number,(e,b,ev))
    def transpose(x,f,h):
        def pairs(k):
            return g.conjunction([_typed(g,t,k,apex(x),apex(E)),
                   g.eq(t.comp(left(E),k),t.comp(h,left(x))),
                   g.eq(t.comp(right(E),k),right(x)),
                   g.eq(t.comp(ev,k),f)])
        return g.conjunction([_typed(g,t,h,x,E),_exists(g,t.m,pairs)])
    def law(x,f):
        return g.implies(_typed(g,t,f,apex(x),B),_unique(g,t.m,lambda h:transpose(x,f,h)))
    return g.finish(g.conjunction([_typed(g,t,ev,apex(E),B),
                                   g.forall_indices([t.n,t.m],law)]))


def _product_options(ambient,x,a):
    for subject in cat.discover_discrete(ambient,[x,a]):
        yield [subject[3],*subject[4]]


def discover_exponentials(ambient,a,b):
    ambient = fc.checked(ambient)
    cat._indices([a,b],2,ambient["objects"])
    for products in product(*[list(_product_options(ambient,x,a)) for x in range(ambient["objects"])]):
        for e in range(ambient["objects"]):
            for ev in fc._hom(ambient,products[e][0],b):
                valid = True
                m = ambient["comp"]
                for x,(p,l,r) in enumerate(products):
                    for f in fc._hom(ambient,p,b):
                        hs = [h for h in fc._hom(ambient,x,e)
                              if any(m[products[e][1]][k]==m[h][l] and m[products[e][2]][k]==r
                                     and m[ev][k]==f for k in fc._hom(ambient,p,products[e][0]))]
                        if len(hs)!=1:
                            valid = False
                            break
                    if not valid:
                        break
                if valid:
                    yield [ambient,a,b,e,ev,list(products)]


def _mono(g,t,m):
    def law(a,b):
        hyp = g.conjunction([g.eq(t.src(a),t.src(b)),g.eq(t.dst(a),t.src(m)),
                             g.eq(t.dst(b),t.src(m)),g.eq(t.comp(m,a),t.comp(m,b))])
        return g.implies(hyp,g.eq(a,b))
    return g.forall_indices([t.m,t.m],law)


def classifier_parts(ambient,terminal,omega,truth):
    cat._category(ambient)
    cat._indices([terminal,omega],2,ambient["objects"])
    cat._indices([truth],1,len(ambient["arrows"]))
    d,f = cat.discrete_diagram(ambient,[])
    return [("universal",[d,ambient,f,terminal,[],False])]


def classifier_goal(ambient,terminal,omega,truth):
    """Truth is mono and each mono has a unique pullback classifier."""
    classifier_parts(ambient,terminal,omega,truth)
    g = cat.Graph()
    t = cat.Tables(g,ambient)
    one,O,tr = map(g.number,(terminal,omega,truth))
    def classifies(m,chi):
        def pullback(p):
            def square(u,v):
                hyp = g.conjunction([g.eq(t.src(u),t.src(v)),g.eq(t.dst(u),t.dst(m)),
                                     g.eq(t.dst(v),one),g.eq(t.comp(chi,u),t.comp(tr,v))])
                def lift(k):
                    return g.conjunction([_typed(g,t,k,t.src(u),t.src(m)),
                                           g.eq(t.comp(m,k),u),g.eq(t.comp(p,k),v)])
                return g.implies(hyp,_unique(g,t.m,lift))
            return g.conjunction([_typed(g,t,p,t.src(m),one),g.eq(t.comp(chi,m),t.comp(tr,p)),
                                   g.forall_indices([t.m,t.m],square)])
        return g.conjunction([_typed(g,t,chi,t.dst(m),O),_exists(g,t.m,pullback)])
    law = g.quantify(t.m,lambda m:g.implies(_mono(g,t,m),_unique(g,t.m,lambda chi:classifies(m,chi))))
    return g.finish(g.conjunction([_typed(g,t,tr,one,O),_mono(g,t,tr),law]))


def _is_mono(a,m):
    s,_ = a["arrows"][m]
    table = a["comp"]
    return all(table[m][f]!=table[m][h] or f==h
               for z in range(a["objects"]) for f in fc._hom(a,z,s) for h in fc._hom(a,z,s))


def _classifies(a,one,tr,m,chi):
    M,X = a["arrows"][m]
    table = a["comp"]
    for p in fc._hom(a,M,one):
        if table[chi][m]!=table[tr][p]:
            continue
        if all(sum(table[m][k]==u and table[p][k]==v for k in fc._hom(a,z,M))==1
               for z in range(a["objects"]) for u in fc._hom(a,z,X) for v in fc._hom(a,z,one)
               if table[chi][u]==table[tr][v]):
            return True
    return False


def discover_classifiers(ambient):
    ambient = fc.checked(ambient)
    monos = [m for m in range(len(ambient["arrows"])) if _is_mono(ambient,m)]
    for terminal in cat.discover_discrete(ambient,[]):
        one = terminal[3]
        for omega in range(ambient["objects"]):
            for tr in fc._hom(ambient,one,omega):
                if tr in monos and all(sum(_classifies(ambient,one,tr,m,chi)
                          for chi in fc._hom(ambient,ambient["arrows"][m][1],omega))==1 for m in monos):
                    yield [ambient,one,omega,tr]


def equalizer_goal(ambient,f,h,e):
    cat._category(ambient)
    cat._indices([f,h,e],3,len(ambient["arrows"]))
    g = cat.Graph()
    t = cat.Tables(g,ambient)
    f,h,e = map(g.number,(f,h,e))
    def law(k):
        def mediates(u):
            return g.conjunction([_typed(g,t,u,t.src(k),t.src(e)),g.eq(t.comp(e,u),k)])
        return g.implies(g.conjunction([g.eq(t.dst(k),t.src(f)),g.eq(t.comp(f,k),t.comp(h,k))]),
                         _unique(g,t.m,mediates))
    return g.finish(g.conjunction([g.eq(t.src(f),t.src(h)),g.eq(t.dst(f),t.dst(h)),
                 g.eq(t.dst(e),t.src(f)),g.eq(t.comp(f,e),t.comp(h,e)),g.quantify(t.m,law)]))


def discover_equalizers(ambient,f,h):
    ambient = fc.checked(ambient)
    cat._indices([f,h],2,len(ambient["arrows"]))
    if ambient["arrows"][f]!=ambient["arrows"][h]:
        raise ValueError("parallel arrows required")
    X,_ = ambient["arrows"][f]
    m = ambient["comp"]
    for E in range(ambient["objects"]):
        for e in fc._hom(ambient,E,X):
            if m[f][e]==m[h][e] and all(sum(m[e][u]==k for u in fc._hom(ambient,z,E))==1
                   for z in range(ambient["objects"]) for k in fc._hom(ambient,z,X) if m[f][k]==m[h][k]):
                yield [ambient,f,h,e]


def topos_parts(ambient,packet):
    """Explicit finite-limit, exponential and classifier coverage."""
    cat._category(ambient)
    if type(packet) is not dict or set(packet)!={"classifier","products","exponentials","equalizers"}:
        raise ValueError("invalid topos packet")
    n,m = ambient["objects"],len(ambient["arrows"])
    one,omega,tr = packet["classifier"]
    classifier = [ambient,one,omega,tr]
    classifier_parts(*classifier)
    products,exps,eqs = (packet[k] for k in ("products","exponentials","equalizers"))
    if any(type(v) is not list for v in (products,exps,eqs)) or len(products)!=n or len(exps)!=n:
        raise ValueError("complete object-pair coverage required")
    if any(type(row) is not list or len(row)!=n for row in products+exps):
        raise ValueError("complete square table required")
    parts = [("classifier",classifier)]
    for x in range(n):
        for a in range(n):
            parts.append(("universal",_product_subject(ambient,x,a,products[x][a])))
            e,ev = exps[x][a] # exponential a^x
            parts.append(("exponential",[ambient,x,a,e,ev,[products[y][x] for y in range(n)]]))
    expected = [(f,h) for f in range(m) for h in range(m) if ambient["arrows"][f]==ambient["arrows"][h]]
    if any(type(row) is not list or len(row)!=3 for row in eqs) or [tuple(row[:2]) for row in eqs]!=expected:
        raise ValueError("complete ordered parallel-arrow coverage required")
    parts.extend(("equalizer",[ambient,*row]) for row in eqs)
    return parts


def discover_topos(ambient):
    """One chosen witness per construction suffices; no absence claim."""
    ambient = fc.checked(ambient)
    classifier = next(discover_classifiers(ambient),None)
    if classifier is None:
        return None
    n,m = ambient["objects"],len(ambient["arrows"])
    products = [[next(_product_options(ambient,x,a),None) for a in range(n)] for x in range(n)]
    if any(p is None for row in products for p in row):
        return None
    exps = []
    for a in range(n):
        row = []
        for b in range(n):
            # Keep the product choices fixed throughout the bundle.
            witness = next((s for s in discover_exponentials(ambient,a,b)
                            if s[-1]==[products[x][a] for x in range(n)]),None)
            if witness is None:
                return None
            row.append(witness[3:5])
        exps.append(row)
    eqs = []
    for f in range(m):
        for h in range(m):
            if ambient["arrows"][f]==ambient["arrows"][h]:
                witness = next(discover_equalizers(ambient,f,h),None)
                if witness is None:
                    return None
                eqs.append(witness[1:])
    return [ambient,{"classifier":classifier[1:],"products":products,"exponentials":exps,"equalizers":eqs}]


def requirements(kind,subject):
    if type(subject) is not list:
        raise ValueError("data-only subject list required")
    if kind=="exponential" and len(subject)==6:
        return exponential_parts(*subject)
    if kind=="classifier" and len(subject)==4:
        return classifier_parts(*subject)
    if kind=="equalizer" and len(subject)==4:
        return [("category",[subject[0]])]
    if kind=="topos" and len(subject)==2:
        return topos_parts(*subject)
    raise ValueError("unknown topos construction")


def _goal(kind,subject):
    if kind in ("category","universal"):
        return cat.goal(kind,subject)
    return goal(kind,subject)


def goal(kind,subject):
    parts = requirements(kind,subject)
    if kind=="exponential":
        return exponential_goal(*subject)
    if kind=="classifier":
        return classifier_goal(*subject)
    if kind=="equalizer":
        return equalizer_goal(*subject)
    return hierarchy.conjunction([_goal(k,s) for k,s in parts])


def proof(graph,kind,subject,ids,names,bodies):
    parts = requirements(kind,subject)
    if graph!=goal(kind,subject) or len(ids)!=len(parts):
        raise ValueError("topos goal or dependency arity mismatch")
    for rid,(key,args) in zip(ids,parts):
        if bodies[rid]["graph"]!=_goal(key,args):
            raise ValueError("topos dependency targets different data")
    if kind=="topos":
        term = names[ids[-1]]
        for rid in reversed(ids[:-1]):
            term = "(And.intro "+names[rid]+" "+term+")"
        return "exact "+term
    return cat.FINITE_TACTIC


def recipe(kind,subject,ids):
    return {"kind":"kernel_compose","rule":"topos_finite","task":kind,"subject":subject,"arguments":ids}


def admit(memory,kind,subject):
    memo = {}
    def visit(key,args):
        sig = tm._digest({"kind":key,"subject":args})
        if sig not in memo:
            if key in ("category","universal"):
                memo[sig] = cat.admit(memory,key,args)
            else:
                ids = [visit(k,s) for k,s in requirements(key,args)]
                memo[sig] = c.admit(memory,goal(key,args),recipe(key,args,ids))
        return memo[sig]
    return visit(kind,subject)


def candidates(kind,ambient):
    if kind=="classifier":
        yield from discover_classifiers(ambient)
    elif kind=="exponential":
        for a,b in product(range(ambient["objects"]),repeat=2):
            yield from discover_exponentials(ambient,a,b)
    elif kind=="equalizer":
        for f,h in product(range(len(ambient["arrows"])),repeat=2):
            if ambient["arrows"][f]==ambient["arrows"][h]:
                yield from discover_equalizers(ambient,f,h)
    elif kind=="countermodel":
        yield from logic.countermodels(ambient)
    elif kind=="heyting":
        subject = logic.discover(ambient)
        if subject is not None:
            yield subject
    elif kind=="topos":
        subject = discover_topos(ambient)
        if subject is not None:
            yield subject
    else:
        raise ValueError("unknown topos exploration")


class ToposLab:
    """Persistent finite category frontier; one coordinator and shared memory."""
    KINDS = ("exponential","classifier","equalizer","topos","heyting","countermodel")
    def __init__(self,path,categories):
        self.categories,self.memory = categories,categories.memory
        self.db = sqlite3.connect(path,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS topos_task(
          seq INTEGER PRIMARY KEY AUTOINCREMENT,category TEXT NOT NULL,kind TEXT NOT NULL,
          cursor TEXT NOT NULL DEFAULT '0',turns INTEGER NOT NULL DEFAULT 0,state TEXT NOT NULL DEFAULT 'pending',
          UNIQUE(category,kind));
        CREATE TABLE IF NOT EXISTS topos_result(id TEXT PRIMARY KEY,body TEXT NOT NULL,proof TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS topos_logic_task(name TEXT PRIMARY KEY,state TEXT NOT NULL DEFAULT 'pending',
          turns INTEGER NOT NULL DEFAULT 0,proof TEXT);
        CREATE TABLE IF NOT EXISTS topos_clock(id INTEGER PRIMARY KEY CHECK(id=1),phase INTEGER NOT NULL);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO topos_clock VALUES (1,0)")
            self.db.executemany("INSERT OR IGNORE INTO topos_logic_task(name) VALUES (?)",((name,) for name in logic.KINDS))

    def close(self):
        self.db.close()

    def register(self,kind,subject):
        if kind=="heyting":
            rid = logic.admit(self.memory,subject)
        elif kind=="countermodel":
            rid = logic.admit_countermodel(self.memory,*subject)
        elif kind=="logic":
            if type(subject) is not list or len(subject)!=1:
                raise ValueError("one constructive logic name required")
            rid = c.admit(self.memory,logic.abstract_goal(subject[0]),logic.abstract_recipe(subject[0]))
        else:
            rid = admit(self.memory,kind,subject)
        body = {"kind":kind,"subject":subject}
        sig = tm._digest(body)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO topos_result VALUES (?,?,?)",(sig,tm._json(body),rid))
        return sig

    def result(self,sig):
        row = self.db.execute("SELECT body,proof FROM topos_result WHERE id=?",(tm._id(sig),)).fetchone()
        if row is None:
            raise ValueError("unknown topos result")
        body = json.loads(row[0])
        if tm._digest(body)!=sig:
            raise ValueError("topos identity mismatch")
        item = self.memory.replay(row[1])
        kind,subject = body["kind"],body["subject"]
        expected = logic.goal(*subject) if kind=="heyting" else (
            logic.countermodel_goal(*subject) if kind=="countermodel" else (
            logic.abstract_goal(*subject) if kind=="logic" else goal(kind,subject)))
        if item["record"]["profile"]!=tm.MATHLIB_PROFILE or item["evidence"]["id"]!=ml.contract(expected)["id"]:
            raise ValueError("topos proof mismatch")
        return item

    def _expand(self):
        for sig, in self.categories.db.execute("SELECT id FROM categorical_category ORDER BY seq"):
            for kind in self.KINDS:
                with self.db:
                    cur = self.db.execute("INSERT OR IGNORE INTO topos_task(category,kind) VALUES (?,?)",(sig,kind))
                if cur.rowcount:
                    return {"status":"proposed","kind":kind,"category":sig}
        return None

    def _work(self):
        row = self.db.execute("""SELECT seq,category,kind,cursor FROM topos_task WHERE state='pending'
                              ORDER BY turns,seq LIMIT 1""").fetchone()
        if row is None:
            return None
        seq,category,kind,raw = row
        cursor = int(raw)
        if cursor<0:
            raise ValueError("invalid cursor")
        state,sig,subject = "pending",None,None
        try:
            ambient = self.categories.category(category)
            subject = next((s for i,s in enumerate(candidates(kind,ambient)) if i==cursor),None)
            if subject is None:
                state,status = "exhausted","exhausted"
            else:
                sig = self.register(kind,subject)
                cursor += 1
                status = "kernel_checked"
        except tm.ReplayFailure as exc:
            status = exc.report.get("status","rejected")
            if status not in ("deferred","unavailable"):
                if subject is None:
                    state = "unresolved"
                else:
                    cursor += 1
        except ValueError:
            state,status = "unresolved","unresolved"
        with self.db:
            self.db.execute("UPDATE topos_task SET cursor=?,turns=turns+1,state=? WHERE seq=?",
                            (str(cursor),state,seq))
        return {"status":status,"kind":kind,"category":category,"result":sig}

    def _logic(self):
        row = self.db.execute("SELECT name FROM topos_logic_task WHERE state='pending' ORDER BY turns,name LIMIT 1").fetchone()
        if row is None:
            return None
        name = row[0]
        sig,rid = None,None
        try:
            sig = self.register("logic",[name])
            rid = self.result(sig)["id"]
            state,status = "proved","kernel_checked"
        except tm.ReplayFailure as exc:
            status = exc.report.get("status","rejected")
            state = "pending" if status in ("deferred","unavailable") else "unresolved"
        except ValueError:
            state,status = "unresolved","unresolved"
        with self.db:
            self.db.execute("UPDATE topos_logic_task SET state=?,turns=turns+1,proof=? WHERE name=?",(state,rid,name))
        return {"status":status,"kind":"logic","name":name,"result":sig}

    def step(self):
        phase = self.db.execute("SELECT phase FROM topos_clock WHERE id=1").fetchone()[0]
        methods = (self._expand,self._work,self._logic)
        event = methods[phase]()
        with self.db:
            self.db.execute("UPDATE topos_clock SET phase=? WHERE id=1",((phase+1)%len(methods),))
        return event or {"status":"idle"}
