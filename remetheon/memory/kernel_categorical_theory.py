"""Finite categorical synthesis with exact, independently replayed Lean goals.

Python enumerators are discovery hints. Finite tables are embedded as Nat
lookup functions in UMIR propositions quantified over Fin, not asserted as
Boolean success flags. All theorem admission uses the pinned axiom audit.
"""
import json
import sqlite3

from remetheon.memory import kernel_categorical_abstraction as abstract
from remetheon.memory import kernel_algebraic_hierarchy as hierarchy
from remetheon.memory import kernel_composition as c
from remetheon.memory import kernel_invariant_theory as k
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm
from mathos.research import finite_categories as fc
from mathos.research import category_limits as cl

PROFILE = tm.MATHLIB_PROFILE
FINITE_TACTIC = "first | decide | (simp [Fin.forall_fin_succ, Fin.exists_fin_succ] <;> decide) | (norm_num [Fin.forall_fin_succ, Fin.exists_fin_succ] <;> decide)"


def _nat(value):
    if type(value) is not int or value < 0:
        raise ValueError("nonnegative integer required")
    return value


def _indices(values,n,extent):
    if type(values) is not list or len(values)!=n:
        raise ValueError("invalid index vector")
    if any(_nat(x)>=extent for x in values):
        raise ValueError("index outside finite carrier")
    return values


def _category(data):
    """Shape/index validation only; the formal graph checks category laws."""
    if type(data) is not dict or set(data)!={"objects","arrows","identities","comp"}:
        raise ValueError("invalid category data")
    n = _nat(data["objects"])
    arrows = data["arrows"]
    if type(arrows) is not list:
        raise ValueError("invalid arrow table")
    m = len(arrows)
    for pair in arrows:
        _indices(pair,2,n)
    _indices(data["identities"],n,m)
    table = data["comp"]
    if type(table) is not list or len(table)!=m:
        raise ValueError("invalid composition table")
    for row in table:
        if type(row) is not list or len(row)!=m:
            raise ValueError("invalid composition row")
        if any(x is not None and _nat(x)>=m for x in row):
            raise ValueError("invalid composition index")
    return data


def _functor(source,target,data):
    source,target = _category(source),_category(target)
    if (type(data) is not dict or set(data)!={"version","source","target","objects","arrows"}
            or data["version"]!="finite-functor/v1" or data["source"]!=tm._digest(source)
            or data["target"]!=tm._digest(target)):
        raise ValueError("functor category identity mismatch")
    _indices(data["objects"],source["objects"],target["objects"])
    _indices(data["arrows"],len(source["arrows"]),len(target["arrows"]))
    return data


def _natural(source,target,f,g,data):
    _functor(source,target,f)
    _functor(source,target,g)
    if (type(data) is not dict or set(data)!={"version","source","target","components","inverse","status"}
            or data["version"]!="finite-natural/v1" or data["source"]!=tm._digest(f)
            or data["target"]!=tm._digest(g)):
        raise ValueError("natural transformation identity mismatch")
    _indices(data["components"],source["objects"],len(target["arrows"]))
    if data["status"]=="natural_isomorphism":
        _indices(data["inverse"],source["objects"],len(target["arrows"]))
    elif data["status"]!="natural_transformation" or data["inverse"] is not None:
        raise ValueError("invalid natural transformation mode")
    return data


class Graph(k.Graph):
    def number(self,value):
        return self.node("nat",value=_nat(value))

    def const(self,name):
        return self.node("const",name=name)

    def fin(self,n):
        return self.app(self.const("Fin"),self.number(n))

    def val(self,x):
        return self.app(self.const("Fin.val"),x)

    def eq(self,x,y):
        return self.binary("eq",x,y)

    def lt(self,x,y):
        return self.app(self.const("Nat.lt"),x,y)

    def implies(self,p,q):
        return self.binary("arrow",p,q)

    def neg(self,p):
        return self.node("not",arg=p)

    def conjunction(self,parts):
        if not parts:
            return self.const("True")
        result = parts[-1]
        for p in reversed(parts[:-1]):
            result = self.binary("and",p,result)
        return result

    def select(self,index,values,default):
        ite = self.const("ite")
        result = default
        for i,value in reversed(list(enumerate(values))):
            result = self.app(ite,self.eq(index,self.number(i)),value,result)
        return result

    def table(self,values,default):
        """Closed Nat -> Nat lookup. Each actual entry remains in the goal."""
        a = self.const("Nat")
        x = self.var()
        root = self.select(x,[self.number(v) for v in values],self.number(default))
        return self.bind("lambda",x,a,root)

    def matrix(self,rows,default):
        a = self.const("Nat")
        x,y = self.var(),self.var()
        choices = [self.app(self.table(row,default),y) for row in rows]
        root = self.select(x,choices,self.number(default))
        return self.bind("lambda",x,a,self.bind("lambda",y,a,root))

    def quantify(self,n,body):
        x = self.var()
        return self.all(self.fin(n),[x],body(self.val(x)))

    def forall_indices(self,sizes,body):
        variables = [self.var() for _ in sizes]
        root = body(*[self.val(v) for v in variables])
        for v,n in reversed(list(zip(variables,sizes))):
            root = self.bind("forall",v,self.fin(n),root)
        return root


class Tables:
    def __init__(self,g,data):
        self.g = g
        self.n,self.m = data["objects"],len(data["arrows"])
        self.sources = g.table([a[0] for a in data["arrows"]],self.n)
        self.targets = g.table([a[1] for a in data["arrows"]],self.n)
        self.ids = g.table(data["identities"],self.m)
        self.comps = g.matrix([[self.m if v is None else v for v in row]
                               for row in data["comp"]],self.m)

    def src(self,f):
        return self.g.app(self.sources,f)

    def dst(self,f):
        return self.g.app(self.targets,f)

    def identity(self,x):
        return self.g.app(self.ids,x)

    def comp(self,g,f):
        return self.g.app(self.comps,g,f)


class Maps:
    def __init__(self,g,f,target):
        self.g = g
        self.o = g.table(f["objects"],target.n)
        self.a = g.table(f["arrows"],target.m)

    def obj(self,x):
        return self.g.app(self.o,x)

    def arr(self,x):
        return self.g.app(self.a,x)


def category_goal(data):
    data = _category(data)
    g = Graph()
    t = Tables(g,data)
    eq,conj = g.eq,g.conjunction
    def bounds(f):
        return conj([g.lt(t.src(f),g.number(t.n)),g.lt(t.dst(f),g.number(t.n))])
    def ids(x):
        i = t.identity(x)
        return conj([g.lt(i,g.number(t.m)),eq(t.src(i),x),eq(t.dst(i),x)])
    def units(f):
        return conj([eq(t.comp(t.identity(t.dst(f)),f),f),
                     eq(t.comp(f,t.identity(t.src(f))),f)])
    def closure(f,h):
        compatible = eq(t.dst(f),t.src(h))
        v = t.comp(h,f)
        return conj([g.implies(compatible,conj([g.lt(v,g.number(t.m)),
                                               eq(t.src(v),t.src(f)),eq(t.dst(v),t.dst(h))])),
                     g.implies(g.neg(compatible),eq(v,g.number(t.m)))])
    def assoc(f,h,j):
        p = conj([eq(t.dst(f),t.src(h)),eq(t.dst(h),t.src(j))])
        return g.implies(p,eq(t.comp(j,t.comp(h,f)),t.comp(t.comp(j,h),f)))
    return g.finish(conj([g.quantify(t.m,bounds),g.quantify(t.n,ids),g.quantify(t.m,units),
                          g.forall_indices([t.m,t.m],closure),
                          g.forall_indices([t.m,t.m,t.m],assoc)]))


def functor_goal(source,target,data):
    data = _functor(source,target,data)
    g = Graph()
    a,b = Tables(g,source),Tables(g,target)
    f = Maps(g,data,b)
    eq,conj = g.eq,g.conjunction
    def obj(x):
        return conj([g.lt(f.obj(x),g.number(b.n)),eq(f.arr(a.identity(x)),b.identity(f.obj(x)))])
    def arrow(x):
        y = f.arr(x)
        return conj([g.lt(y,g.number(b.m)),eq(b.src(y),f.obj(a.src(x))),
                     eq(b.dst(y),f.obj(a.dst(x)))])
    def comp(x,y):
        return g.implies(eq(a.dst(x),a.src(y)),eq(f.arr(a.comp(y,x)),b.comp(f.arr(y),f.arr(x))))
    return g.finish(conj([g.quantify(a.n,obj),g.quantify(a.m,arrow),
                          g.forall_indices([a.m,a.m],comp)]))


def natural_goal(source,target,f,g_data,data):
    data = _natural(source,target,f,g_data,data)
    g = Graph()
    a,b = Tables(g,source),Tables(g,target)
    f,h = Maps(g,f,b),Maps(g,g_data,b)
    table = g.table(data["components"],b.m)
    inv = g.table(data["inverse"],b.m) if data["inverse"] is not None else None
    at = lambda x:g.app(table,x)
    eq,conj = g.eq,g.conjunction
    def component(x):
        v = at(x)
        parts = [g.lt(v,g.number(b.m)),eq(b.src(v),f.obj(x)),eq(b.dst(v),h.obj(x))]
        if inv is not None:
            u = g.app(inv,x)
            parts += [g.lt(u,g.number(b.m)),eq(b.src(u),h.obj(x)),eq(b.dst(u),f.obj(x)),
                      eq(b.comp(u,v),b.identity(f.obj(x))),eq(b.comp(v,u),b.identity(h.obj(x)))]
        return conj(parts)
    def square(x):
        return eq(b.comp(h.arr(x),at(a.src(x))),b.comp(at(a.dst(x)),f.arr(x)))
    return g.finish(conj([g.quantify(a.n,component),g.quantify(a.m,square)]))


def universal_goal(diagram,ambient,f,apex,legs,dual):
    _functor(diagram,ambient,f)
    if type(dual) is not bool:
        raise ValueError("invalid dual flag")
    _indices([apex],1,ambient["objects"])
    _indices(legs,diagram["objects"],len(ambient["arrows"]))
    g = Graph()
    d,a = Tables(g,diagram),Tables(g,ambient)
    f = Maps(g,f,a)
    eq,conj = g.eq,g.conjunction
    def cone(x,ls):
        def square(j):
            left = g.select(d.src(j),ls,g.number(a.m))
            right = g.select(d.dst(j),ls,g.number(a.m))
            return eq(a.comp(right,f.arr(j)),left) if dual else eq(a.comp(f.arr(j),left),right)
        parts = [g.lt(x,g.number(a.n))]
        for i,leg in enumerate(ls):
            obj = f.obj(g.number(i))
            s,t = (obj,x) if dual else (x,obj)
            parts += [g.lt(leg,g.number(a.m)),eq(a.src(leg),s),eq(a.dst(leg),t)]
        return conj(parts+[g.quantify(d.m,square)])
    chosen = [g.number(v) for v in legs]
    apex = g.number(apex)
    def universal(x,*ls):
        def mediates(h):
            s,t = (apex,x) if dual else (x,apex)
            parts = [eq(a.src(h),s),eq(a.dst(h),t)]
            parts += [eq(a.comp(h,p) if dual else a.comp(p,h),q) for p,q in zip(chosen,ls)]
            return conj(parts)
        h,j = g.var(),g.var()
        hv,jv = g.val(h),g.val(j)
        unique = g.all(g.fin(a.m),[j],g.implies(mediates(jv),eq(jv,hv)))
        witness = g.bind("exists",h,g.fin(a.m),conj([mediates(hv),unique]))
        return g.implies(cone(x,ls),witness)
    return g.finish(conj([cone(apex,chosen),
                          g.forall_indices([a.n]+[a.m]*d.n,universal)]))


def equivalence_parts(source,target,data):
    """Quasi-inverse functors and natural isomorphisms, without triangle data."""
    if type(data) is not dict or set(data)!={"version","forward","backward","unit","counit"} or data["version"]!="finite-equivalence/v1":
        raise ValueError("invalid equivalence packet")
    f,h = data["forward"],data["backward"]
    _functor(source,target,f)
    _functor(target,source,h)
    # Construct composites from exact maps; their laws are checked separately.
    gf = fc.compose(source,target,source,f,h)
    fg = fc.compose(target,source,target,h,f)
    unit,counit = data["unit"],data["counit"]
    if any(type(n) is not dict or n.get("status")!="natural_isomorphism" for n in (unit,counit)):
        raise ValueError("equivalence needs componentwise inverses")
    return [("functor",[source,target,f]),("functor",[target,source,h]),
            ("natural",[source,source,fc.identity(source),gf,unit]),
            ("natural",[target,target,fg,fc.identity(target),counit])]


def requirements(kind,subject):
    if type(subject) is not list:
        raise ValueError("data-only subject required")
    if kind=="category" and len(subject)==1:
        return []
    if kind=="functor" and len(subject)==3:
        return [("category",[subject[0]]),("category",[subject[1]])]
    if kind=="natural" and len(subject)==5:
        a,b,f,g,_ = subject
        return [("functor",[a,b,f]),("functor",[a,b,g])]
    if kind=="universal" and len(subject)==6:
        return [("functor",subject[:3])]
    if kind=="equivalence" and len(subject)==3:
        return equivalence_parts(*subject)
    raise ValueError("unknown categorical subject")


def goal(kind,subject):
    requirements(kind,subject)
    if kind=="category":
        return category_goal(*subject)
    if kind=="functor":
        return functor_goal(*subject)
    if kind=="natural":
        return natural_goal(*subject)
    if kind=="universal":
        return universal_goal(*subject)
    return hierarchy.conjunction([goal(key,args) for key,args in equivalence_parts(*subject)])


def proof(graph,kind,subject,ids,names,bodies):
    deps = requirements(kind,subject)
    if graph!=goal(kind,subject) or len(ids)!=len(deps):
        raise ValueError("categorical goal or dependency arity mismatch")
    for rid,(key,args) in zip(ids,deps):
        if bodies[rid]["graph"]!=goal(key,args):
            raise ValueError("categorical dependency targets different data")
    if kind=="equivalence":
        term = names[ids[-1]]
        for rid in reversed(ids[:-1]):
            term = "(And.intro "+names[rid]+" "+term+")"
        return "exact "+term
    # Finite quantified propositions over explicit lookups have decidable
    # instances. No native_decide, sorry, or caller-provided proof source.
    return FINITE_TACTIC


def recipe(kind,subject,ids):
    return {"kind":"kernel_compose","rule":"categorical_finite",
            "task":kind,"subject":subject,"arguments":ids}


def admit(memory,kind,subject):
    """Replay exact prerequisites, sharing repeated subproblems in one admission."""
    memo = {}
    def visit(key,args):
        sig = tm._digest({"kind":key,"subject":args})
        if sig not in memo:
            deps = [visit(k,a) for k,a in requirements(key,args)]
            memo[sig] = c.admit(memory,goal(key,args),recipe(key,args,deps))
        return memo[sig]
    return visit(kind,subject)


def discrete_diagram(ambient,objects):
    """Empty or discrete diagrams give initial/terminal or (co)products."""
    ambient = fc.checked(ambient)
    if type(objects) is not list:
        raise ValueError("diagram objects must be a list")
    _indices(objects,len(objects),ambient["objects"])
    d = fc.poset(len(objects),[[i,i] for i in range(len(objects))])
    return d,fc.functor(d,ambient,objects,[ambient["identities"][x] for x in objects])


def discover_discrete(ambient,objects,*,dual=False):
    """Yield exact universal subjects; binary diagrams are products/coproducts."""
    d,f = discrete_diagram(ambient,objects)
    for u in cl.discover_limits(d,ambient,f,dual=dual):
        cone = u["cone"]
        yield [d,ambient,f,cone["apex"],cone["legs"],dual]


def generated_categories(n):
    """Finite reviewed families, with no fixed object-count ceiling."""
    _nat(n)
    yield fc.poset(n,[[i,i] for i in range(n)])
    yield fc.poset(n,[[i,j] for i in range(n) for j in range(i,n)])


def _candidates(kind,source,target):
    if kind=="functor":
        for f in fc.discover_functors(source,target):
            yield "functor",[source,target,f]
    elif kind=="natural":
        for f in fc.discover_functors(source,target):
            for g in fc.discover_functors(source,target):
                for n in fc.discover_natural(source,target,f,g):
                    yield "natural",[source,target,f,g,n]
    elif kind=="equivalence":
        for e in fc.discover_equivalences(source,target):
            yield "equivalence",[source,target,e]
    elif kind in ("limit","colimit"):
        dual = kind=="colimit"
        for f in fc.discover_functors(source,target):
            for u in cl.discover_limits(source,target,f,dual=dual):
                cone = u["cone"]
                yield "universal",[source,target,f,cone["apex"],cone["legs"],dual]
    else:
        raise ValueError("unknown categorical exploration")


class CategoryLab:
    """Persistent finite category/pair frontier with fair rotating phases.

    Candidate cursors are decimal strings and replay the deterministic finite
    enumerator on restart. A step may require expensive enumeration.
    """
    KINDS = ("functor","natural","equivalence","limit","colimit")
    def __init__(self,path,memory):
        self.memory = memory
        self.db = sqlite3.connect(path,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS categorical_category(
          seq INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT NOT NULL UNIQUE,body TEXT NOT NULL,proof TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS categorical_pair(
          seq INTEGER PRIMARY KEY AUTOINCREMENT,source TEXT NOT NULL,target TEXT NOT NULL,kind TEXT NOT NULL,
          cursor TEXT NOT NULL DEFAULT '0',turns INTEGER NOT NULL DEFAULT 0,state TEXT NOT NULL DEFAULT 'pending',
          UNIQUE(source,target,kind));
        CREATE TABLE IF NOT EXISTS categorical_result(
          id TEXT PRIMARY KEY,kind TEXT NOT NULL,body TEXT NOT NULL,proof TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS categorical_abstract_task(
          seq INTEGER PRIMARY KEY AUTOINCREMENT,body TEXT NOT NULL UNIQUE,
          state TEXT NOT NULL DEFAULT 'pending',turns INTEGER NOT NULL DEFAULT 0,proof TEXT);
        CREATE TABLE IF NOT EXISTS categorical_clock(
          id INTEGER PRIMARY KEY CHECK(id=1),phase INTEGER NOT NULL,height TEXT NOT NULL,family INTEGER NOT NULL);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO categorical_clock VALUES (1,0,'0',0)")
            for kind in abstract.KINDS:
                self.propose_abstract(kind)

    def close(self):
        self.db.close()

    def _store(self,kind,subject,rid):
        body = {"kind":kind,"subject":subject}
        sig = tm._digest(body)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO categorical_result VALUES (?,?,?,?)",
                            (sig,kind,tm._json(body),rid))
        return sig

    def add(self,data):
        data = _category(data)
        sig = tm._digest(data)
        row = self.db.execute("SELECT proof FROM categorical_category WHERE id=?",(sig,)).fetchone()
        if row:
            self.category(sig)
            self._store("category",[data],row[0])
            return sig
        rid = admit(self.memory,"category",[data])
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO categorical_category(id,body,proof) VALUES (?,?,?)",
                            (sig,tm._json(data),rid))
        self._store("category",[data],rid)
        return sig

    def category(self,sig):
        row = self.db.execute("SELECT body,proof FROM categorical_category WHERE id=?",(tm._id(sig),)).fetchone()
        if row is None:
            raise ValueError("unknown category")
        data = json.loads(row[0])
        if tm._digest(data)!=sig:
            raise ValueError("category identity mismatch")
        self._verify("category",[data],row[1])
        return data

    def _verify(self,kind,subject,rid):
        item = self.memory.replay(rid)
        expected = abstract.goal(*subject) if kind=="abstract" else goal(kind,subject)
        if item["record"]["profile"]!=PROFILE or item["evidence"]["id"]!=ml.contract(expected)["id"]:
            raise ValueError("categorical proof mismatch")
        return item

    def result(self,sig):
        row = self.db.execute("SELECT kind,body,proof FROM categorical_result WHERE id=?",(tm._id(sig),)).fetchone()
        if row is None:
            raise ValueError("unknown categorical result")
        body = json.loads(row[1])
        if tm._digest(body)!=sig or body["kind"]!=row[0]:
            raise ValueError("categorical result identity mismatch")
        return self._verify(row[0],body["subject"],row[2])

    def register(self,kind,subject):
        """Check a caller-supplied finite candidate, then persist its evidence."""
        if kind=="category":
            self.add(subject[0])
        rid = admit(self.memory,kind,subject)
        return self._store(kind,subject,rid)

    def propose_abstract(self,kind,object_level=0,hom_level=0):
        subject = [kind,object_level,hom_level]
        abstract.goal(*subject)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO categorical_abstract_task(body) VALUES (?)",
                            (tm._json(subject),))
        return tm._digest({"kind":"abstract","subject":subject})

    def _abstract(self):
        row = self.db.execute("""SELECT seq,body FROM categorical_abstract_task WHERE state='pending'
                                ORDER BY turns,seq LIMIT 1""").fetchone()
        if row is None:
            return None
        seq,raw = row
        subject = json.loads(raw)
        sig,rid = None,None
        try:
            rid = abstract.admit(self.memory,*subject)
            sig = self._store("abstract",subject,rid)
            state,status = "proved","kernel_checked"
        except tm.ReplayFailure as exc:
            status = exc.report.get("status","rejected")
            state = "pending" if status in ("deferred","unavailable") else "unresolved"
        except ValueError:
            state,status = "unresolved","unresolved"
        with self.db:
            self.db.execute("UPDATE categorical_abstract_task SET state=?,turns=turns+1,proof=? WHERE seq=?",
                            (state,rid,seq))
        return {"status":status,"kind":"abstract","subject":subject,"result":sig}

    def _generate(self):
        height,family = self.db.execute("SELECT height,family FROM categorical_clock WHERE id=1").fetchone()
        height = int(height)
        data = next(v for i,v in enumerate(generated_categories(height)) if i==family)
        try:
            sig = self.add(data)
        except tm.ReplayFailure as exc:
            status = exc.report.get("status","rejected")
            sig = None
            if status in ("deferred","unavailable"):
                return {"status":status,"height":height}
        else:
            status = "category_checked"
        with self.db:
            self.db.execute("UPDATE categorical_clock SET height=?,family=? WHERE id=1",
                            (str(height+family),1-family))
        return {"status":status,"category":sig,"height":height}

    def _expand(self):
        for a,b in self.db.execute("""SELECT a.id,b.id FROM categorical_category a CROSS JOIN categorical_category b
                                    ORDER BY max(a.seq,b.seq),a.seq,b.seq"""):
            for kind in self.KINDS:
                with self.db:
                    cursor = self.db.execute("INSERT OR IGNORE INTO categorical_pair(source,target,kind) VALUES (?,?,?)",
                                             (a,b,kind))
                if cursor.rowcount:
                    return {"status":"pair_proposed","source":a,"target":b,"kind":kind}
        return None

    def _work(self):
        row = self.db.execute("""SELECT seq,source,target,kind,cursor FROM categorical_pair WHERE state='pending'
                                ORDER BY turns,seq LIMIT 1""").fetchone()
        if row is None:
            return None
        seq,a,b,kind,raw = row
        index = int(raw)
        if index<0:
            raise ValueError("invalid categorical cursor")
        sig = None
        state = "pending"
        candidate = None
        try:
            source,target = self.category(a),self.category(b)
            candidate = next((item for i,item in enumerate(_candidates(kind,source,target)) if i==index),None)
            if candidate is None:
                state,status = "exhausted","exhausted"
            else:
                task,subject = candidate
                rid = admit(self.memory,task,subject)
                sig = self._store(task,subject,rid)
                index += 1
                status = "kernel_checked"
        except tm.ReplayFailure as exc:
            status = exc.report.get("status","rejected")
            if status not in ("deferred","unavailable"):
                if candidate is None:
                    state = "unresolved"
                else:
                    index += 1
        except ValueError:
            state,status = "unresolved","unresolved"
        with self.db:
            self.db.execute("UPDATE categorical_pair SET cursor=?,turns=turns+1,state=? WHERE seq=?",
                            (str(index),state,seq))
        return {"status":status,"kind":kind,"result":sig,"source":a,"target":b}

    def step(self):
        phase = self.db.execute("SELECT phase FROM categorical_clock WHERE id=1").fetchone()[0]
        methods = (self._generate,self._expand,self._work,self._abstract)
        event = methods[phase]()
        with self.db:
            self.db.execute("UPDATE categorical_clock SET phase=? WHERE id=1",((phase+1)%len(methods),))
        return event or {"status":"idle","phase":phase}
