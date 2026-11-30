"""Diagnostic for malformed authored input and blocker resource semantics.
These are not proof-admission exploits or valid typed Claim objects.
"""
from dataclasses import dataclass
from mathos.proof_analysis.recursive_gaps import analyze_recursive
from mathos.proof_analysis.tga_engine import Limits, minimal_blockers


@dataclass(frozen=True)
class Claim:
    state: str
    routes: tuple = ()


def probe():
    def graph(routes):
        return {'a':Claim('open'), 'b':Claim('open'),
                'x':Claim('derived',routes)}
    valid = analyze_recursive(graph((('a',),)), 'x')
    invalid = analyze_recursive(graph((iter(['a']),)), 'x')
    print('VALID', valid['status'], valid['minimal_completion_sets'])
    print('CONSUMED_ITERATOR', invalid['status'], invalid['minimal_completion_sets'],
          invalid['mathematical_certification'])
    assert valid['minimal_completion_sets'] == [['a']]
    assert invalid['minimal_completion_sets'] == [[]]
    string = analyze_recursive(graph(('ab',)), 'x')
    print('STRING_ROUTE', string['status'], string['minimal_completion_sets'])
    assert string['minimal_completion_sets'] == [['a','b']]
    blockers = minimal_blockers([['a','b']],limits=Limits(max_retained_sets=1))
    print('BLOCKER_RETAINED_LIMIT', blockers)
    assert len(blockers) == 2


if __name__ == '__main__':
    probe()
