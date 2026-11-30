"""Exact UMIR renderer/contract controls, not Lean or generator replay."""
import copy
import unittest
from mathos.memory import mathlib_adapter as ml

G = {'nodes': [{'op':'const','name':'Nat'}, {'op':'var','binder':0},
               {'op':'eq','left':1,'right':1},
               {'op':'forall','binder':0,'domain':0,'body':2}], 'root':3}


class IdentityControls(unittest.TestCase):
    def test_same_render_distinct_graph(self):
        a = ml.contract(G)
        extra = copy.deepcopy(G)
        extra['nodes'].append({'op':'nat','value':0})
        b = ml.contract(extra)
        self.assertEqual(a['goal'],b['goal'])
        self.assertNotEqual(a['id'],b['id'])
        alpha = copy.deepcopy(G)
        alpha['nodes'][1]['binder'] = alpha['nodes'][3]['binder'] = 9
        self.assertNotEqual(a['id'],ml.contract(alpha)['id'])

    def test_malformed_graphs(self):
        for index, node in ((1,{'op':'var','binder':1}),
                            (0,{'op':'type','level':True}),
                            (2,{'op':'eq','left':3,'right':1}),
                            (0,{'op':'const','name':'Nat\naxiom injected : False'})):
            graph = copy.deepcopy(G)
            graph['nodes'][index] = node
            with self.assertRaises(ValueError):
                ml.contract(graph)

    def test_lexical_shadowing_changes_identity(self):
        # ∀ x, ∃ y, x = y vs ∀ x, ∃ x, x = x. Reused binder labels
        # mean lexical shadowing, not a globally unique variable identity.
        graph = {'nodes':[{'op':'const','name':'Nat'}, {'op':'var','binder':0},
                          {'op':'var','binder':1}, {'op':'eq','left':1,'right':2},
                          {'op':'exists','binder':1,'domain':0,'body':3},
                          {'op':'forall','binder':0,'domain':0,'body':4}], 'root':5}
        a = ml.contract(graph)
        graph['nodes'][2]['binder'] = graph['nodes'][4]['binder'] = 0
        b = ml.contract(graph)
        self.assertNotEqual(a['goal'],b['goal'])
        self.assertNotEqual(a['id'],b['id'])
        self.assertIn('∃ (v0',b['goal'])


if __name__=='__main__':
    unittest.main()
