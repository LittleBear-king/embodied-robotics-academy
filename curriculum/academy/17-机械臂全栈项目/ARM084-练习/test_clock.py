from dataclasses import replace
from itertools import product
from unittest import TestCase

from paper_clock import Card, Decision, SCOPE, assess

def cell(lo,hi,r,n=1,x='paper-value'):
    return Card(n,x,lo,hi,r)

def independent(cut,use,budget,p):
    if p.receipt not in set(range(use+1)):
        return Decision('not_seen','unknown','not_checked','out_of_snapshot')
    received = 'on_time' if p.receipt in set(range(cut+1)) else 'late'
    worlds = set(range(p.lo,p.hi+1))
    if not worlds <= set(range(p.receipt+1)):
        return Decision(received,'unknown','not_checked','order_unproved')
    feasible = {t for t in range(use+1) if t+budget >= use}
    if worlds <= feasible:
        tag='fresh'
    elif worlds.isdisjoint(feasible):
        tag='expired'
    else:
        tag='age_unproved'
    return Decision(received,tag,'first','paper_admitted' if (received,tag)==('on_time','fresh') else 'hold')

class Timing(TestCase):
    def test_witnesses(self):
        pairs = (
           (cell(6,6,7), Decision('late','fresh','first','hold')),
           (cell(0,1,3), Decision('on_time','expired','first','hold')),
           (cell(4,4,6), Decision('on_time','fresh','first','paper_admitted')),
           (cell(3,4,6), Decision('on_time','age_unproved','first','hold')),
           (cell(4,7,6), Decision('on_time','unknown','not_checked','order_unproved')),
           (cell(6,7,9), Decision('not_seen','unknown','not_checked','out_of_snapshot')),
        )
        for p,want in pairs:
            self.assertEqual(assess({},p)[1],want)
        self.assertEqual(assess({},replace(cell(4,4,6),seq=True))[1].disposition,'invalid_card')
        with self.assertRaises(ValueError):
            assess({},cell(4,4,6),cutoff=9)

    def test_repeat_namespace_and_collision(self):
        stale=cell(0,1,3)
        mid,stat=assess({},stale)
        self.assertEqual(stat.identity,'first')
        self.assertEqual(assess(mid,replace(stale,receipt=7)),
                         (mid,Decision('late','expired','duplicate','hold')))
        a=cell(4,4,6,n=2)
        rec,first=assess(mid,a)
        self.assertEqual(first.disposition,'paper_admitted')
        self.assertEqual(assess(rec,replace(a,content='other'))[1].identity,'conflict')
        self.assertEqual(assess(rec,replace(a,lo=3))[1].identity,'conflict')
        self.assertEqual(assess(rec,replace(a,receipt=7))[1].identity,'duplicate')
        for i in range(4):
            key=list(SCOPE)
            key[i]='other'
            changed=replace(a,scope=tuple(key))
            self.assertEqual(assess(rec,changed)[1].disposition,'scope_unproved')
            self.assertEqual(assess(rec,changed,scope=tuple(key))[1].identity,'first')
        self.assertEqual(assess(rec,cell(4,4,6,n=3))[1].identity,'first')
        bad=cell(4,7,6,n=9)
        unchanged,_=assess(rec,bad)
        self.assertEqual(unchanged,rec)
        self.assertEqual(assess(unchanged,cell(4,4,6,n=9))[1].identity,'first')

    def test_independent_worlds(self):
        n=0
        for cutoff,use,budget,lo,hi,r in product((0,3,6),(6,8),(0,1,4,8),range(10),range(10),range(10)):
            if lo>hi:
                continue
            c=cell(lo,hi,r)
            result=assess({},c,cutoff,use,budget)[1]
            self.assertEqual(result,independent(cutoff,use,budget,c))
            n+=1
        self.assertEqual(n,13200)
