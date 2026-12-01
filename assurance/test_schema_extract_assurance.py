"""Exact extracted functions; independent lexical tree and binding oracles.

Only syntactic fragments are used. Contract/alpha equality are fixture helpers,
not production UMIR, matching, Lean, memory or proof admission.
"""
from dataclasses import dataclass
import itertools as it
from pathlib import Path
import random
import unittest

_BIND = {'forall', 'exists', 'lambda'}
_REFS = ('left', 'right', 'arg', 'fn', 'domain', 'body')

class ResourceLimitError(RuntimeError): pass

@dataclass(frozen=True)
class Limits:
    max_nodes: int = 20000
    max_work: int = 5000000
    max_retained_sets: int = 100000
    max_frontier: int = 10000

class Budget:
    def __init__(self, limits=Limits()):
        self.limits, self.work = limits, 0
    def tick(self, amount=1):
        self.work += amount
        if self.work > self.limits.max_work: raise ResourceLimitError('work')

def _append(nodes, graph):
    """Copy a validated closed graph, adjusting only node references."""
    offset = len(nodes)
    for original in graph["nodes"]:
        node = dict(original)
        for key in ("left", "right", "arg", "fn", "domain", "body"):
            if key in node:
                node[key] += offset
        if "args" in node:
            node["args"] = [j + offset for j in node["args"]]
        nodes.append(node)
    return offset + graph["root"]

# Reference: expand DAG into tree using lexical stack/de Bruijn distance.
# A free parameter is replaced by an already closed canonical tree.
def tree(graph, free=None):
    free = {} if free is None else free
    def walk(i, stack):
        n = graph['nodes'][i]; op = n['op']
        if op == 'var':
            b = n['binder']
            if b in stack: return ('bound', stack[::-1].index(b))
            if b in free: return free[b]
            raise ValueError('free variable')
        if op in ('forall','exists','lambda'):
            return (op,walk(n['domain'],stack),walk(n['body'],stack+(n['binder'],)))
        if op in ('and','arrow','eq'):
            return (op,walk(n['left'],stack),walk(n['right'],stack))
        if op == 'app': return (op,walk(n['fn'],stack),tuple(walk(j,stack) for j in n['args']))
        if op == 'not': return (op,walk(n['arg'],stack))
        if op == 'const': return (op,n['name'])
        if op == 'prop': return (op,)
        raise ValueError('unsupported fixture')
    return walk(graph['root'],())

def _contract(profile, graph): return {'goal':repr(tree(graph))}
def alpha_equal(a,b,*,profile): return tree(a)==tree(b)

# Execute the exact two functions pinned in the assurance evidence file.
extract = Path(__file__).with_name('schema_function_extract.py')
if not extract.exists(): extract = Path(__file__).with_name('evidence') / extract.name
exec(compile(extract.read_text(), str(extract), 'exec'))

def graph(*nodes): return {'nodes':list(nodes),'root':len(nodes)-1}
A=graph({'op':'const','name':'True'})
B=graph({'op':'const','name':'False'})
C=graph({'op':'prop'},{'op':'var','binder':0},{'op':'forall','binder':0,'domain':0,'body':1})

class SchemaExtract(unittest.TestCase):
    def test_lexical_scope_random_dags(self):
        rng=random.Random(567)
        for _ in range(2500):
            ns=[{'op':'prop'},{'op':'var','binder':0},{'op':'var','binder':1}]
            for i in range(3,rng.randrange(5,16)):
                op=rng.choice(['forall','exists','lambda','and','arrow','eq','app','not'])
                j=lambda:rng.randrange(i)
                if op in _BIND: n={'op':op,'binder':rng.randrange(3),'domain':j(),'body':j()}
                elif op=='app': n={'op':op,'fn':j(),'args':[j(),j()]}
                elif op=='not': n={'op':op,'arg':j()}
                else: n={'op':op,'left':j(),'right':j()}
                ns.append(n)
            g=graph(*ns); args=[rng.choice([A,B,C]),rng.choice([A,B,C])]
            expected=tree(g,{i:tree(a) for i,a in enumerate(args)})
            self.assertEqual(tree(_instantiate_scoped(g,[0,1],args,'fixture',Budget())),expected)
        print('2500 scoped DAG/tree comparisons, syntactic fragments only')

    def test_joint_unions_exhaustive(self):
        pieces=[{i:a} for i in range(2) for a in (A,B)]+[{0:a,1:b} for a,b in it.product((A,B),repeat=2)]
        def signature(args):return tuple(tree(a) for a in args)
        checks=0
        for mask in range(256):
            chosen=[p for i,p in enumerate(pieces) if mask>>i&1]
            expected=set()
            for args in it.product((A,B),repeat=2):
                compatible=[p for p in chosen if all(tree(v)==tree(args[k]) for k,v in p.items())]
                if set().union(*(set(p) for p in compatible))=={0,1}: expected.add(signature(args))
            for order in (chosen,list(reversed(chosen))):
                got={signature(x) for x in _joint_bindings(order,[0,1],'fixture',Budget())}
                self.assertEqual(got,expected);checks+=1
        print('512 partial-binding stream cases; exhaustive compatible coverage oracle')

    def test_scope_and_limit_controls(self):
        g=graph({'op':'var','binder':0},{'op':'forall','binder':0,'domain':0,'body':0},{'op':'and','left':0,'right':1})
        self.assertEqual(tree(_instantiate_scoped(g,[0],[C],'fixture',Budget())),tree(g,{0:tree(C)}))
        for p,a in [([0],[]),([0,0],[A,B]),([0],[graph({'op':'var','binder':0})])]:
            with self.assertRaises(ValueError):_instantiate_scoped(g,p,a,'fixture',Budget())
        for lim in (Limits(max_nodes=1),Limits(max_work=1),Limits(max_retained_sets=1)):
            with self.assertRaises(ResourceLimitError):_instantiate_scoped(g,[0],[A],'fixture',Budget(lim))
        with self.assertRaises(ResourceLimitError):list(_joint_bindings([{0:A},{1:B}],[0,1],'fixture',Budget(Limits(max_frontier=1))))
        print('shadowing domain reference; 7 malformed/limit controls rejected')

if __name__=='__main__':unittest.main()
