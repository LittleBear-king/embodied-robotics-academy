from itertools import combinations_with_replacement, product
from unittest import TestCase

from paper_pair import Execution, Obs, Outcome, pair

HOME = ('desk-era1', 'paper-clock-v1', 'fixture')
OTHER = ('desk-era2', 'paper-clock-v1', 'fixture')
A = Execution(HOME, 'A', 'effective', (1,2,5,6))
B = Execution(HOME, 'B', 'effective', (6,7,10,11))
S = Execution(HOME, 'C', 'sent')
Q = Execution(HOME, 'D', 'accepted')
R = Execution(HOME, 'E', 'result')

def oracle(obs, windows):
    """Independent point-set semantics; finite integer-endpoint exercise only."""
    sample = set(range(obs.span[0], obs.span[1] + 1))
    permissions = {}
    for identity, (a,b,c,d) in windows:
        worlds = [set(range(first, last))
                  for first, last in product(range(a,b+1), range(c,d+1))]
        permissions[identity] = (sample <= set.intersection(*worlds),
                                 not sample.isdisjoint(set.union(*worlds)))
    names = tuple(sorted(k for k, (_, may) in permissions.items() if may))
    if len(names) > 1:
        return Outcome('competing_possible', possible=names)
    if not names:
        return Outcome('no_possible')
    if permissions[names[0]][0]:
        return Outcome('paired', names[0], names)
    return Outcome('coverage_not_certain', possible=names)

class PaperTest(TestCase):
    def test_witnesses(self):
        for receipt in (4,8,12):
            self.assertEqual(pair(Obs(HOME,(3,4),receipt),(A,B,S,Q,R),True),
                             Outcome('paired','A',('A',)))
        self.assertEqual(pair(Obs(HOME,(4,6),8),(A,B),True),
                         Outcome('competing_possible',possible=('A','B')))
        self.assertEqual(pair(Obs(HOME,(4,5),8),(A,B),True),
                         Outcome('coverage_not_certain',possible=('A',)))
        self.assertEqual(pair(Obs(HOME,(6,6),8),(A,B),True),
                         Outcome('coverage_not_certain',possible=('B',)))
        self.assertEqual(pair(Obs(HOME,(8,8),9),(A,B),True),
                         Outcome('paired','B',('B',)))
        self.assertEqual(pair(Obs(HOME,(11,11),12),(A,B),True),Outcome('no_possible'))

    def test_closed_open_and_precedence(self):
        o = Obs(HOME,(3,4),8)
        self.assertEqual(pair(o,(A,S,Q,R),None),Outcome('coverage_unknown'))
        self.assertEqual(pair(o,(A,S,Q,R),False),Outcome('coverage_incomplete'))
        self.assertEqual(pair(Obs(HOME,None,8),(A,),True),Outcome('capture_unknown'))
        self.assertEqual(pair(Obs(HOME,(True,4),8),(A,),True),Outcome('capture_invalid'))
        self.assertEqual(pair(Obs(HOME,(4,3),8),(A,),True),Outcome('capture_invalid'))
        self.assertEqual(pair(o,(S,Q,R),True),Outcome('no_possible'))
        self.assertEqual(pair(o,(A,Execution(HOME,'F','effective',(3,4,4,5))),True),
                         Outcome('execution_invalid'))

    def test_identity_and_weak_competition(self):
        o = Obs(HOME,(3,4),8)
        alien = Execution(OTHER,'A','effective',(1,2,4,5))
        diff_map = Execution(('desk-era1','paper-clock-v2','fixture'),'X','effective',(1,2,4,5))
        diff_channel = Execution(('desk-era1','paper-clock-v1','camera'),'Y','effective',(1,2,4,5))
        self.assertEqual(pair(o,(alien,A,A,diff_map,diff_channel),True),Outcome('paired','A',('A',)))
        change = Execution(HOME,'A','effective',(1,2,4,5))
        self.assertEqual(pair(o,(A,change),True),Outcome('execution_conflict'))
        self.assertEqual(pair(o,(change,A),True),Outcome('execution_conflict'))
        weak = Execution(HOME,'B','effective',(4,6,8,9))
        self.assertEqual(pair(o,(A,weak),True),Outcome('competing_possible',possible=('A','B')))
        self.assertEqual(pair(o,(weak,A),True),Outcome('competing_possible',possible=('A','B')))

    def test_independent_worlds(self):
        endpoints = [x for x in combinations_with_replacement(range(5),4) if x[1] < x[2]]
        self.assertEqual(len(endpoints),35)
        counts = {}
        for wa, wb, span in product(endpoints,endpoints,combinations_with_replacement(range(5),2)):
            ob = Obs(HOME,span,99)
            expected = oracle(ob,(('A',wa),('B',wb)))
            actual = pair(ob,(Execution(HOME,'A','effective',wa),Execution(HOME,'B','effective',wb)),True)
            self.assertEqual(actual, expected, (wa,wb,span))
            counts[actual.reason] = 1 + counts.get(actual.reason,0)
        self.assertEqual(sum(counts.values()),18375)
        self.assertEqual(set(counts),{'paired','no_possible','coverage_not_certain','competing_possible'})
