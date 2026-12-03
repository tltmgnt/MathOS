"""Finite Heyting algebra discovery and constructive propositional semantics.

These are finite ordered algebra models, not a claim that every Heyting
algebra is the subobject lattice of an admitted topos.
"""
from remetheon.memory import kernel_categorical_theory as cat
from remetheon.memory import kernel_composition as c
from mathos.research import finite_categories as fc

KINDS = ("modus_ponens","currying","disjunction_elimination","double_negation_intro","residuation_elimination")


def _order(ambient):
    ambient = fc.checked(ambient)
    n = ambient["objects"]
    return [[bool(fc._hom(ambient,x,y)) for y in range(n)] for x in range(n)]


def discover(ambient):
    """Infer meet, join, implication, bottom and top from the order."""
    le = _order(ambient)
    n = len(le)
    if not n or any(le[x][y] and le[y][x] for x in range(n) for y in range(n) if x!=y):
        return None
    def unique(xs):
        return xs[0] if len(xs)==1 else None
    bottom = unique([x for x in range(n) if all(le[x])])
    top = unique([x for x in range(n) if all(le[y][x] for y in range(n))])
    if bottom is None or top is None:
        return None
    meet,join,imp = [],[],[]
    for x in range(n):
        mr,jr = [],[]
        for y in range(n):
            lowers = [z for z in range(n) if le[z][x] and le[z][y]]
            uppers = [z for z in range(n) if le[x][z] and le[y][z]]
            mr.append(unique([z for z in lowers if all(le[w][z] for w in lowers)]))
            jr.append(unique([z for z in uppers if all(le[z][w] for w in uppers)]))
        meet.append(mr)
        join.append(jr)
    if any(z is None for table in (meet,join) for row in table for z in row):
        return None
    for x in range(n):
        row = []
        for y in range(n):
            eligible = [z for z in range(n) if le[meet[z][x]][y]]
            row.append(unique([z for z in eligible if all(le[w][z] for w in eligible)]))
        imp.append(row)
    if any(z is None for row in imp for z in row):
        return None
    return [ambient,{"bottom":bottom,"top":top,"meet":meet,"join":join,"imp":imp}]


def goal(ambient,packet):
    cat._category(ambient)
    n = ambient["objects"]
    if type(packet) is not dict or set(packet)!={"bottom","top","meet","join","imp"}:
        raise ValueError("invalid Heyting packet")
    cat._indices([packet["bottom"],packet["top"]],2,n)
    for key in ("meet","join","imp"):
        table = packet[key]
        if type(table) is not list or len(table)!=n:
            raise ValueError("invalid operation table")
        for row in table:
            cat._indices(row,n,n)
    g = cat.Graph()
    order = [[int(any(a==[x,y] for a in ambient["arrows"])) for y in range(n)] for x in range(n)]
    order = g.matrix(order,0)
    meet,join,imp = [g.matrix(packet[k],n) for k in ("meet","join","imp")]
    b,t = g.number(packet["bottom"]),g.number(packet["top"])
    le = lambda x,y:g.eq(g.app(order,x,y),g.number(1))
    m = lambda x,y:g.app(meet,x,y)
    j = lambda x,y:g.app(join,x,y)
    r = lambda x,y:g.app(imp,x,y)
    And,arrow = g.conjunction,g.implies
    def pair(x,y):
        return And([arrow(And([le(x,y),le(y,x)]),g.eq(x,y)),
                    le(m(x,y),x),le(m(x,y),y),le(x,j(x,y)),le(y,j(x,y))])
    def triple(x,y,z):
        return And([arrow(And([le(x,y),le(y,z)]),le(x,z)),
                    arrow(And([le(z,x),le(z,y)]),le(z,m(x,y))),
                    arrow(And([le(x,z),le(y,z)]),le(j(x,y),z)),
                    g.binary("iff",le(m(z,x),y),le(z,r(x,y)))])
    return g.finish(And([g.quantify(n,lambda x:And([le(x,x),le(b,x),le(x,t)])),
                        g.forall_indices([n,n],pair),g.forall_indices([n,n,n],triple)]))


def proof(graph,subject,source,names,bodies):
    if type(subject) is not list or len(subject)!=2 or graph!=goal(*subject):
        raise ValueError("Heyting goal mismatch")
    if bodies[source]["graph"]!=cat.category_goal(subject[0]):
        raise ValueError("Heyting order dependency mismatch")
    return cat.FINITE_TACTIC


def recipe(subject,source):
    return {"kind":"kernel_compose","rule":"heyting_finite","subject":subject,"source":source}


def admit(memory,subject):
    source = cat.admit(memory,"category",[subject[0]])
    return c.admit(memory,goal(*subject),recipe(subject,source))


def abstract_goal(name):
    """Constructive logic laws with explicit Prop binders."""
    if name not in KINDS:
        raise ValueError("unknown constructive theorem")
    if name=="residuation_elimination":
        return residuation_goal()
    g = cat.Graph()
    prop = g.node("prop")
    p,q,r = [g.var() for _ in range(3)]
    A = g.implies
    if name=="modus_ponens":
        body = A(g.conjunction([p,A(p,q)]),q)
        variables = [p,q]
    elif name=="currying":
        body = g.binary("iff",A(g.conjunction([p,q]),r),A(p,A(q,r)))
        variables = [p,q,r]
    elif name=="disjunction_elimination":
        body = A(A(p,r),A(A(q,r),A(g.binary("or",p,q),r)))
        variables = [p,q,r]
    else:
        body = A(p,g.neg(g.neg(p)))
        variables = [p]
    return g.finish(g.all(prop,variables,body))


def abstract_proof(graph,name):
    if graph!=abstract_goal(name):
        raise ValueError("constructive theorem goal mismatch")
    return {
        "modus_ponens":"exact (fun P Q h => h.2 h.1)",
        "currying":"exact (fun P Q R => Iff.intro (fun h p q => h ⟨p,q⟩) (fun h pq => h pq.1 pq.2))",
        "disjunction_elimination":"exact (fun P Q R hp hq h => Or.elim h hp hq)",
        "double_negation_intro":"exact (fun P p hn => hn p)",
        "residuation_elimination":"exact (fun A le meet imp hr hres x y => (hres x y (imp x y)).mpr (hr (imp x y)))",
    }[name]


def abstract_recipe(name):
    return {"kind":"kernel_compose","rule":"heyting_abstract","name":name}

def residuation_goal():
    """Abstract implication elimination follows from a meet/imp adjunction."""
    g = cat.Graph()
    U,P = g.node("type",level=0),g.node("prop")
    A,le,meet,imp,x,y,z = [g.var() for _ in range(7)]
    arr = g.implies
    L = lambda a,b:g.app(le,a,b)
    M = lambda a,b:g.app(meet,a,b)
    R = lambda a,b:g.app(imp,a,b)
    refl = g.all(A,[x],L(x,x))
    adj = g.all(A,[x,y,z],g.binary("iff",L(M(z,x),y),L(z,R(x,y))))
    conclusion = g.all(A,[x,y],L(M(R(x,y),x),y))
    body = arr(refl,arr(adj,conclusion))
    for v,domain in reversed([(A,U),(le,arr(A,arr(A,P))),
                              (meet,arr(A,arr(A,A))),(imp,arr(A,arr(A,A)))]):
        body = g.bind("forall",v,domain,body)
    return g.finish(body)


def countermodel_goal(subject,element):
    if type(subject) is not list or len(subject)!=2:
        raise ValueError("invalid Heyting subject")
    ambient,packet = subject
    goal(ambient,packet)
    n = ambient["objects"]
    cat._indices([element],1,n)
    g = cat.Graph()
    j,r = g.matrix(packet["join"],n),g.matrix(packet["imp"],n)
    a,b,t = map(g.number,(element,packet["bottom"],packet["top"]))
    return g.finish(g.neg(g.eq(g.app(j,a,g.app(r,a,b)),t)))


def countermodel_proof(graph,subject,element,source,names,bodies):
    if graph!=countermodel_goal(subject,element):
        raise ValueError("excluded-middle countermodel goal mismatch")
    if bodies[source]["graph"]!=goal(*subject):
        raise ValueError("countermodel Heyting dependency mismatch")
    return cat.FINITE_TACTIC


def countermodel_recipe(subject,element,source):
    return {"kind":"kernel_compose","rule":"heyting_countermodel","subject":subject,
            "element":element,"source":source}


def countermodels(ambient):
    subject = discover(ambient)
    if subject is None:
        return
    p = subject[1]
    for x in range(ambient["objects"]):
        if p["join"][x][p["imp"][x][p["bottom"]]]!=p["top"]:
            yield [subject,x]


def admit_countermodel(memory,subject,element):
    source = admit(memory,subject)
    return c.admit(memory,countermodel_goal(subject,element),
                   countermodel_recipe(subject,element,source))
