from dataclasses import replace
from fractions import Fraction as Q
from itertools import product
from statistics import mean
from unittest import TestCase

from paper_review import Card, Report, review

CARDS = (
 Card('a',10,12), Card('b',10,8), Card('c',10,11), Card('d',10,15),
 Card('e',10,9), Card('f',None,10), Card('g',10,None,('occluded',)),
 Card('h',10,7,('stale',)), Card('i',10,None,('ambiguous',)), Card('j',10,None),
)

def independent(cards,tol):
    universe = {c.placement for c in cards}
    byid = {c.placement:c for c in cards}
    sets = {k:{c.placement for c in cards if k in c.diagnostics}
            for k in ('stale','occluded','ambiguous','low_quality')}
    sets['no_response'] = {c.placement for c in cards if c.prediction is None}
    remain = universe.copy()
    assigned = {}
    for k,v in sets.items():
        assigned[k] = len(remain & v)
        remain -= v
    truth = {c.placement for c in cards if c.reference is not None}
    paired = remain & truth
    hit = {i for i in paired if byid[i].prediction in
           range(byid[i].reference-tol,byid[i].reference+tol+1)}
    gaps = [Q(byid[i].prediction)-Q(byid[i].reference) for i in paired]
    worlds = [Q(len(hit)+sum(bits),len(universe))
              for bits in product((0,1),repeat=len(remain-truth))] if universe else []
    return Report(len(universe),len(remain),len(truth),len(paired),len(hit),
                  tuple(sorted((k,v) for k,v in assigned.items() if v)),
                  mean(gaps) if gaps else None, mean(map(abs,gaps)) if gaps else None,
                  max(map(abs,gaps)) if gaps else None,
                  (min(worlds),max(worlds)) if worlds else None)

class TestReview(TestCase):
    def test_complete_example(self):
        expected = Report(10,6,9,5,4,(('ambiguous',1),('no_response',1),('occluded',1),('stale',1)),
                          Q(1),Q(11,5),5,(Q(2,5),Q(1,2)))
        self.assertEqual(review(CARDS),expected)
        self.assertEqual(review(reversed(CARDS)),expected)
        filtered = review(tuple(replace(c,diagnostics=('low_quality',)) if c.placement=='d' else c for c in CARDS))
        self.assertEqual((filtered.output,filtered.paired,filtered.pass_,filtered.signed,filtered.absolute),
                         (5,4,4,Q(0),Q(3,2)))
        self.assertEqual(review(CARDS,1).pass_,2)
        translated = tuple(replace(c,reference=c.reference+100 if c.reference is not None else None,
                                  prediction=c.prediction+100 if c.prediction is not None else None) for c in CARDS)
        self.assertEqual(review(translated),expected)

    def test_precedence_and_empty(self):
        a = Card('a',0,0,('occluded','stale'))
        self.assertEqual(review((a,)).reasons,(('stale',1),))
        self.assertIsNone(review((a,)).absolute)
        self.assertIsNone(review(()).success_band)
        self.assertEqual(review((Card('a',None,1),)).success_band,(Q(0),Q(1)))
        for bad in (Card('a',None,None),Card('b',True,1),Card('c',1,2,('other',))):
            with self.assertRaises(ValueError): review((a,bad))
        with self.assertRaises(ValueError): review((),True)

    def test_independent_placement_universe(self):
        possibilities = list(product((None,10),(None,8,11,13),
                                     ((),('occluded',),('ambiguous','stale'))))
        n = 0
        for a,b,c in product(possibilities,repeat=3):
            cards = (Card('a',*a),Card('b',*b),Card('c',*c))
            self.assertEqual(review(cards),independent(cards,2),cards)
            n += 1
        self.assertEqual(n,13824)
