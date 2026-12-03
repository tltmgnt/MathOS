"""Kernel-checked algebraic hierarchies, reviewed maps and countermodels.

A profile is an explicit conjunction of law propositions, not a Lean
typeclass or a declaration of mathematical novelty. All generated proofs
are data-bound recipes and replay through the existing axiom audit.
"""
import json
import sqlite3

from remetheon.memory import autonomous_kernel_theory as t
from remetheon.memory import kernel_composition as c
from remetheon.memory import kernel_invariant_theory as k
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm
from remetheon.memory.proof_discovery import subgraph

PROFILE = tm.MATHLIB_PROFILE
PARENTS = {
    "additive_group": (),
    "commutative_semiring": (),
    "commutative_ring": ("commutative_semiring","additive_group"),
    "field": ("commutative_ring",),
    "regular_module": ("commutative_ring",),
}
LOCAL_LAWS = {
    "additive_group": ("add_assoc","add_comm","add_left_unit","add_right_unit","add_inverse"),
    "commutative_semiring": ("add_assoc","add_comm","add_left_unit","add_right_unit",
                            "mul_assoc","mul_comm","mul_left_unit","mul_right_unit",
                            "left_distrib","right_distrib","left_zero","right_zero"),
    "commutative_ring": (),
    "field": ("nontrivial","mul_inverse"),
    "regular_module": ("scalar_one","scalar_assoc","scalar_add_vector","scalar_add_scalar"),
}
CARRIER_PROFILES = {
    "Nat": ("commutative_semiring",),
    "Int": ("additive_group","commutative_semiring","commutative_ring","regular_module"),
    "Real": tuple(PARENTS),
}
MAPS = (
    ("Nat","Nat","identity"),("Int","Int","identity"),("Real","Real","identity"),
    ("Nat","Int","nat_cast"),("Nat","Real","nat_cast"),("Int","Real","int_cast"),
    ("Int","Int","negation"),("Real","Real","negation"),
)
MAP_LAWS = {
    "semiring_hom": ("add","mul","zero","one"),
    "additive_iso": ("add","zero","left_inverse","right_inverse"),
}
MODES = ("image","descend","reflect")


def _check_profile(carrier, name):
    if carrier not in CARRIER_PROFILES or name not in CARRIER_PROFILES[carrier]:
        raise ValueError("unsupported carrier/profile candidate")


def _number(g, a, carrier, n):
    value = g.node("nat",value=n)
    if carrier != "Nat":
        value = g.binary("ascribe",g.app(g.node("const",name="Nat.cast"),value),a)
    return value


def concrete_law(carrier, law):
    """Generate one exact law. Scalars act by multiplication on their own ring."""
    k.carrier(carrier)
    if law in {op+"_"+name for op in ("add","mul") for name in
               ("assoc","comm","left_unit","right_unit")}:
        op,name = law.split("_",1)
        return k.concrete_law(carrier,op,name)
    g = k.Graph()
    a = g.copy(k.carrier(carrier))
    add,mul = g.copy(k.operation(carrier,"add")),g.copy(k.operation(carrier,"mul"))
    x,y,z = g.var(),g.var(),g.var()
    zero,one = _number(g,a,carrier,0),_number(g,a,carrier,1)
    p = lambda u,v:g.app(add,u,v)
    m = lambda u,v:g.app(mul,u,v)
    eq = lambda u,v:g.binary("eq",u,v)
    if law == "add_inverse" and carrier!="Nat":
        nx = g.binary("ascribe",g.app(g.node("const",name="Neg.neg"),x),a)
        # In a commutative additive monoid this one-sided law suffices.
        root = g.all(a,[x],eq(p(x,nx),zero))
    elif law == "left_distrib":
        root = g.all(a,[x,y,z],eq(m(x,p(y,z)),p(m(x,y),m(x,z))))
    elif law == "right_distrib":
        root = g.all(a,[x,y,z],eq(m(p(x,y),z),p(m(x,z),m(y,z))))
    elif law == "left_zero":
        root = g.all(a,[x],eq(m(zero,x),zero))
    elif law == "right_zero":
        root = g.all(a,[x],eq(m(x,zero),zero))
    elif law == "nontrivial" and carrier=="Real":
        root = g.node("not",arg=eq(zero,one))
    elif law == "mul_inverse" and carrier=="Real":
        inv = g.binary("ascribe",g.app(g.node("const",name="Inv.inv"),x),a)
        root = g.all(a,[x],g.binary("arrow",g.node("not",arg=eq(x,zero)),eq(m(x,inv),one)))
    elif law == "scalar_one" and carrier!="Nat":
        root = g.all(a,[x],eq(m(one,x),x))
    elif law == "scalar_assoc" and carrier!="Nat":
        root = g.all(a,[x,y,z],eq(m(m(x,y),z),m(x,m(y,z))))
    elif law == "scalar_add_vector" and carrier!="Nat":
        root = g.all(a,[x,y,z],eq(m(x,p(y,z)),p(m(x,y),m(x,z))))
    elif law == "scalar_add_scalar" and carrier!="Nat":
        root = g.all(a,[x,y,z],eq(m(p(x,y),z),p(m(x,z),m(y,z))))
    else:
        raise ValueError("unsupported concrete hierarchy law")
    return g.finish(root)


def conjunction(graphs):
    if not graphs:
        raise ValueError("nonempty law bundle required")
    if len(graphs)==1:
        return graphs[0]
    g = k.Graph()
    roots = [g.copy(graph) for graph in graphs]
    root = roots[-1]
    for left in reversed(roots[:-1]):
        root = g.binary("and",left,root)
    return g.finish(root)


def profile_parts(carrier, name):
    _check_profile(carrier,name)
    return ([profile_goal(carrier,p) for p in PARENTS[name]]
            + [concrete_law(carrier,law) for law in LOCAL_LAWS[name]])


def profile_goal(carrier, name):
    return conjunction(profile_parts(carrier,name))


def mapping(source, target, name):
    if (source,target,name) not in MAPS:
        raise ValueError("map not in reviewed grammar")
    g = k.Graph()
    a,b = g.copy(k.carrier(source)),g.copy(k.carrier(target))
    x = g.var()
    if name=="identity":
        body = x
    else:
        symbol = {"nat_cast":"Nat.cast","int_cast":"Int.cast","negation":"Neg.neg"}[name]
        body = g.app(g.node("const",name=symbol),x)
    return g.finish(g.bind("lambda",x,a,g.binary("ascribe",body,b)))


def map_profiles(source,target,name):
    mapping(source,target,name)
    result = [] if name=="negation" else ["semiring_hom"]
    if source==target:
        result.append("additive_iso")
    return result


def map_law(source,target,name,law):
    g = k.Graph()
    a,b = g.copy(k.carrier(source)),g.copy(k.carrier(target))
    f = g.copy(mapping(source,target,name))
    x,y = g.var(),g.var()
    fx = lambda u:g.app(f,u)
    eq = lambda u,v:g.binary("eq",u,v)
    if law in ("add","mul"):
        p,q = g.copy(k.operation(source,law)),g.copy(k.operation(target,law))
        root = g.all(a,[x,y],eq(fx(g.app(p,x,y)),g.app(q,fx(x),fx(y))))
    elif law in ("zero","one"):
        n = int(law=="one")
        root = eq(fx(_number(g,a,source,n)),_number(g,b,target,n))
    elif law in ("left_inverse","right_inverse") and source==target:
        # The reviewed self maps are involutions; both inverse equations
        # are nevertheless separately represented and replayed.
        root = g.all(a,[x],eq(fx(fx(x)),x))
    else:
        raise ValueError("unsupported map law")
    return g.finish(root)


def map_parts(source,target,name,profile):
    if profile not in map_profiles(source,target,name):
        raise ValueError("unsupported map profile")
    return [map_law(source,target,name,law) for law in MAP_LAWS[profile]]


def map_goal(source,target,name,profile):
    return conjunction(map_parts(source,target,name,profile))


def abstract_distributivity(mode, source_level=0, target_level=0):
    """Carrier-polymorphic transfer at explicit, independently chosen levels."""
    if mode not in MODES or any(type(n) is not int or n<0 for n in (source_level,target_level)):
        raise ValueError("unsupported transfer mode or universe level")
    g = k.Graph()
    ua,ub = g.node("type",level=source_level),g.node("type",level=target_level)
    a,b,pa,ma,pb,mb,f = [g.var() for _ in range(7)]
    binders = [(a,ua),(b,ub),(pa,k._op_type(g,a)),(ma,k._op_type(g,a)),
               (pb,k._op_type(g,b)),(mb,k._op_type(g,b)),(f,g.binary("arrow",a,b))]
    eq = lambda u,v:g.binary("eq",u,v)
    fx = lambda x:g.app(f,x)
    def hom(p,q):
        x,y = g.var(),g.var()
        return g.all(a,[x,y],eq(fx(g.app(p,x,y)),g.app(q,fx(x),fx(y))))
    def dist(domain,p,m,image=False):
        x,y,z = g.var(),g.var(),g.var()
        args = [fx(v) for v in (x,y,z)] if image else [x,y,z]
        u,v,w = args
        return g.all(domain,[x,y,z],eq(g.app(m,u,g.app(p,v,w)),
                                     g.app(p,g.app(m,u,v),g.app(m,u,w))))
    guards = [hom(pa,pb),hom(ma,mb)]
    if mode!="image":
        inverse = g.var()
        binders.append((inverse,g.binary("arrow",b,a)))
        x = g.var()
        if mode=="descend":
            guards.append(g.all(b,[x],eq(fx(g.app(inverse,x)),x)))
        else:
            guards.append(g.all(a,[x],eq(g.app(inverse,fx(x)),x)))
    guards.append(dist(b,pb,mb) if mode=="reflect" else dist(a,pa,ma))
    body = dist(a,pb,mb,True) if mode=="image" else (
        dist(b,pb,mb) if mode=="descend" else dist(a,pa,ma))
    for guard in reversed(guards):
        body = g.binary("arrow",guard,body)
    for var,domain in reversed(binders):
        body = g.bind("forall",var,domain,body)
    return g.finish(body)


def generic_proof(graph,mode,source_level,target_level):
    if graph!=abstract_distributivity(mode,source_level,target_level):
        raise ValueError("generic theorem recipe targets a different graph")
    prefix = "intro A B pa ma pb mb f "
    if mode=="image":
        return prefix+"ha hm hd x y z; simpa only [ha, hm] using (congrArg f (hd x y z))"
    if mode=="descend":
        return (prefix+"g ha hm hr hd x y z; "
                "simpa only [ha, hm, hr] using (congrArg f (hd (g x) (g y) (g z)))")
    return (prefix+"g ha hm hl hd x y z; apply (Function.LeftInverse.injective hl); "
            "simpa only [ha, hm] using (hd (f x) (f y) (f z))")


def image_specialization(source,target,name):
    if "semiring_hom" not in map_profiles(source,target,name):
        raise ValueError("image transfer requires a reviewed semiring map candidate")
    terms = [k.carrier(source),k.carrier(target),k.operation(source,"add"),
             k.operation(source,"mul"),k.operation(target,"add"),
             k.operation(target,"mul"),mapping(source,target,name)]
    generic = abstract_distributivity("image")
    specialized = t.instance(generic,terms)
    root = specialized["root"]
    for _ in range(3):
        root = specialized["nodes"][root]["right"]
    return generic,terms,specialized,subgraph(specialized,root)


def countermodel_goal(name,laws):
    laws = k._guards(laws)
    if name not in k.INVARIANTS or set(k.INVARIANTS[name]).issubset(laws):
        raise ValueError("no reviewed countermodel for a sufficient guard set")
    return t.negation(k.abstract_invariant(name,laws))


def countermodel_proof(graph,name,laws):
    """Explicit two/three-element or Nat countermodels, never failed search."""
    if graph!=countermodel_goal(name,laws):
        raise ValueError("countermodel targets a different graph")
    if name=="commuting_translations" and "comm" not in laws:
        # Left projection is associative and idempotent but its translations
        # are distinct constant functions and do not commute.
        args = " ".join("(by intros; rfl)" for _ in laws)
        return ("exact (fun h => (by decide : true ≠ false) "
                "(h Bool (fun x _ => x) "+args+" true false false))")
    if name=="idempotent_translation" and "idem" not in laws:
        args = " ".join({"assoc":"Nat.add_assoc","comm":"Nat.add_comm"}[law] for law in laws)
        return ("exact (fun h => (by decide : (2 : Nat) ≠ 1) "
                "(h Nat Nat.add "+args+" 1 0))")
    # On Fin 3, x*x=x, and x*y is the third element when x≠y.
    # This is a commutative idempotent operation but not associative.
    op = ("(fun (x y : Fin 3) => if x = y then x else if x = 0 then "
          "(if y = 1 then 2 else 1) else if y = 0 then (if x = 1 then 2 else 1) else 0)")
    proofs = {"comm":"(by intro x y; fin_cases x <;> fin_cases y <;> decide)",
              "idem":"(by intro x; fin_cases x <;> decide)"}
    args = " ".join(proofs[law] for law in laws)
    if name=="commuting_translations":
        lhs,rhs,values = f"{op} 0 ({op} 1 0)",f"{op} 1 ({op} 0 0)","0 1 0"
    else:
        lhs,rhs,values = f"{op} 0 ({op} 0 1)",f"{op} 0 1","0 1"
    return ("exact (fun h => (by decide : ¬ ("+lhs+" = "+rhs+")) "
            "(h (Fin 3) "+op+" "+args+" "+values+"))")


def probe_goal(kind,subject):
    if type(subject) is not list:
        raise ValueError("data-only subject list required")
    if kind=="law" and len(subject)==2:
        return concrete_law(*subject)
    if kind=="map_law" and len(subject)==4:
        return map_law(*subject)
    raise ValueError("unknown hierarchy probe")


def probe_proof(graph,kind,subject):
    if graph!=probe_goal(kind,subject):
        raise ValueError("probe targets a different graph")
    return ("intros; first | rfl | (simp_all; done) | (norm_cast; done) | "
            "(norm_num; done) | (ring; done) | (field_simp; done) | exact?")


def bundle_parts(kind,subject):
    if type(subject) is not list:
        raise ValueError("data-only subject list required")
    if kind=="profile" and len(subject)==2:
        return profile_parts(*subject)
    if kind=="map" and len(subject)==4:
        return map_parts(*subject)
    raise ValueError("unknown hierarchy bundle")


def bundle_proof(graph,kind,subject,ids,names,bodies):
    parts = bundle_parts(kind,subject)
    if graph!=conjunction(parts) or len(ids)!=len(parts):
        raise ValueError("bundle target or arity mismatch")
    for rid,expected in zip(ids,parts):
        if bodies[rid]["graph"]!=expected:
            raise ValueError("law dependency targets a different proposition")
    proof = names[ids[-1]]
    for rid in reversed(ids[:-1]):
        proof = "(And.intro "+names[rid]+" "+proof+")"
    return "exact "+proof


def forget_proof(graph,carrier,child,parent,source,names,bodies):
    _check_profile(carrier,child)
    if parent not in PARENTS[child] or graph!=profile_goal(carrier,parent):
        raise ValueError("invalid hierarchy parent")
    if bodies[source]["graph"]!=profile_goal(carrier,child):
        raise ValueError("source hierarchy profile mismatch")
    index = PARENTS[child].index(parent)
    count = len(profile_parts(carrier,child))
    path = ".2"*index + (".1" if index<count-1 else "")
    return "exact "+names[source]+path


def recipe(rule,**kwargs):
    return {"kind":"kernel_compose","rule":rule,**kwargs}


def _goal(kind,subject):
    if kind in ("law","map_law"):
        return probe_goal(kind,subject)
    if kind in ("profile","map"):
        return conjunction(bundle_parts(kind,subject))
    if kind=="generic":
        return abstract_distributivity(*subject)
    if kind=="countermodel":
        return countermodel_goal(subject[0],subject[1:])
    if kind=="image":
        return image_specialization(*subject)[3]
    raise ValueError("unknown hierarchy task")


class HierarchyLab:
    """Recoverable single-coordinator frontier; all records share theorem memory."""
    def __init__(self,path,memory):
        self.memory = memory
        self.db = sqlite3.connect(path,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS hierarchy_scan(proof TEXT PRIMARY KEY,status TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS hierarchy_seed(carrier TEXT NOT NULL,proof TEXT NOT NULL,
          PRIMARY KEY(carrier,proof));
        CREATE TABLE IF NOT EXISTS hierarchy_task(
          seq INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT NOT NULL,subject TEXT NOT NULL,
          state TEXT NOT NULL DEFAULT 'pending',turns INTEGER NOT NULL DEFAULT 0,
          proof TEXT,UNIQUE(kind,subject));
        CREATE TABLE IF NOT EXISTS hierarchy_clock(id INTEGER PRIMARY KEY CHECK(id=1),phase INTEGER NOT NULL);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO hierarchy_clock VALUES (1,0)")
            for mode in MODES:
                self._schedule("generic",[mode,0,0])
            for name,required in k.INVARIANTS.items():
                for laws in k.guard_sets():
                    if not set(required).issubset(laws):
                        self._schedule("countermodel",[name,*laws])

    def close(self):
        self.db.close()

    def _schedule(self,kind,subject):
        _goal(kind,subject)
        self.db.execute("INSERT OR IGNORE INTO hierarchy_task(kind,subject) VALUES (?,?)",
                        (kind,tm._json(subject)))

    def _profile(self,carrier,name):
        for parent in PARENTS[name]:
            self._profile(carrier,parent)
        for law in LOCAL_LAWS[name]:
            self._schedule("law",[carrier,law])
        self._schedule("profile",[carrier,name])

    def seed(self,proof):
        item = self.memory.replay(proof)
        if item["record"]["profile"]!=PROFILE:
            raise ValueError("same-profile seed required")
        graph = item["record"]["graph"]
        nodes = subgraph(graph,graph["root"])["nodes"]
        carriers = [a for a in CARRIER_PROFILES if {"op":"const","name":a} in nodes]
        with self.db:
            for carrier in carriers:
                self.db.execute("INSERT OR IGNORE INTO hierarchy_seed VALUES (?,?)",(carrier,proof))
                for profile in CARRIER_PROFILES[carrier]:
                    self._profile(carrier,profile)
                for a,b,name in MAPS:
                    if a!=carrier:
                        continue
                    for profile in map_profiles(a,b,name):
                        for law in MAP_LAWS[profile]:
                            self._schedule("map_law",[a,b,name,law])
                        self._schedule("map",[a,b,name,profile])
                    if "semiring_hom" in map_profiles(a,b,name):
                        self._schedule("image",[a,b,name])
            self.db.execute("INSERT OR REPLACE INTO hierarchy_scan VALUES (?,'scanned')",(proof,))
        return carriers

    def _scan(self):
        for rid, in self.memory.db.execute("SELECT id FROM theorem_record WHERE profile=? ORDER BY id",(PROFILE,)):
            if self.db.execute("SELECT 1 FROM hierarchy_scan WHERE proof=?",(rid,)).fetchone():
                continue
            try:
                found = self.seed(rid)
            except tm.ReplayFailure as exc:
                status = exc.report.get("status","rejected")
                if status in ("deferred","unavailable"):
                    return {"status":status,"source":rid}
                found = []
            except ValueError:
                found = []
            with self.db:
                self.db.execute("INSERT OR IGNORE INTO hierarchy_scan VALUES (?,'unusable')",(rid,))
            return {"status":"scanned","source":rid,"carriers":found}
        return None

    def result(self,kind,subject):
        expected = _goal(kind,subject)
        row = self.db.execute("SELECT state,proof FROM hierarchy_task WHERE kind=? AND subject=?",
                              (kind,tm._json(subject))).fetchone()
        if row is None or row[0]!="proved":
            return None
        item = self.memory.replay(row[1])
        if item["record"]["profile"]!=PROFILE or item["evidence"]["id"]!=ml.contract(expected)["id"]:
            raise ValueError("hierarchy result proof mismatch")
        return row[1]

    def _requirements(self,kind,subject):
        if kind=="profile":
            a,name = subject
            return [("profile",[a,p]) for p in PARENTS[name]] + [
                ("law",[a,law]) for law in LOCAL_LAWS[name]]
        if kind=="map":
            return [("map_law",subject[:3]+[law]) for law in MAP_LAWS[subject[3]]]
        if kind=="image":
            return [("generic",["image",0,0]),("map_law",subject+["add"]),
                    ("map_law",subject+["mul"]),("law",[subject[0],"left_distrib"])]
        return []

    def _prove(self,kind,subject):
        graph = _goal(kind,subject)
        if kind in ("law","map_law"):
            return c.admit(self.memory,graph,recipe("hierarchy_probe",probe=kind,subject=subject))
        if kind=="generic":
            mode,a,b = subject
            return c.admit(self.memory,graph,recipe("hierarchy_generic",mode=mode,levels=[a,b]))
        if kind=="countermodel":
            return c.admit(self.memory,graph,recipe("hierarchy_countermodel",name=subject[0],laws=subject[1:]))
        ids = [self.result(key,args) for key,args in self._requirements(kind,subject)]
        if not all(ids):
            return None
        if kind in ("profile","map"):
            return c.admit(self.memory,graph,recipe("hierarchy_bundle",bundle=kind,subject=subject,arguments=ids))
        _,terms,specialized,target = image_specialization(*subject)
        inst = c.admit(self.memory,specialized,recipe("specialize",function=ids[0],terms=terms))
        return c.admit(self.memory,target,recipe("apply",function=inst,arguments=ids[1:]))

    def forget(self,carrier,child,parent):
        source = self.result("profile",[carrier,child])
        if source is None:
            raise ValueError("no checked child profile")
        return c.admit(self.memory,profile_goal(carrier,parent),
                       recipe("hierarchy_forget",carrier=carrier,child=child,parent=parent,source=source))

    def necessary_guards(self,name):
        """Checked countermodels even with every other reviewed guard present."""
        if name not in k.INVARIANTS:
            raise ValueError("unknown invariant")
        result = {}
        for law in k.INVARIANTS[name]:
            remaining = [other for other in k.GUARD_LAWS if other!=law]
            rid = self.result("countermodel",[name,*remaining])
            if rid is not None:
                result[law] = rid
        return result

    def _work(self):
        rows = self.db.execute("SELECT seq,kind,subject FROM hierarchy_task WHERE state='pending' ORDER BY turns,seq").fetchall()
        for seq,kind,raw in rows:
            subject = json.loads(raw)
            states = [self.db.execute("SELECT state FROM hierarchy_task WHERE kind=? AND subject=?",
                                      (key,tm._json(args))).fetchone() for key,args in self._requirements(kind,subject)]
            if any(row is None or row[0]=="unresolved" for row in states):
                state,proof = "unresolved",None
            elif any(row[0]!="proved" for row in states):
                continue
            else:
                proof = None
                try:
                    proof = self._prove(kind,subject)
                    state = "proved" if proof else "pending"
                except tm.ReplayFailure as exc:
                    state = "pending" if exc.report.get("status") in ("deferred","unavailable") else "unresolved"
                except ValueError:
                    state = "unresolved"
            with self.db:
                self.db.execute("UPDATE hierarchy_task SET state=?,turns=turns+1,proof=? WHERE seq=?",
                                (state,proof,seq))
            return {"status":state,"kind":kind,"subject":subject,"proof":proof}
        return None

    def step(self):
        phase = self.db.execute("SELECT phase FROM hierarchy_clock WHERE id=1").fetchone()[0]
        methods = (self._scan,self._work) if phase==0 else (self._work,self._scan)
        event = methods[0]()
        if event is None:
            event = methods[1]()
        with self.db:
            self.db.execute("UPDATE hierarchy_clock SET phase=? WHERE id=1",(1-phase,))
        return event or {"status":"idle"}
