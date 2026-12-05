from dataclasses import replace
from itertools import product
from unittest import TestCase
from paper_timeout import Fact, Findings, review

P='lesson-step'
C='paper-era'
def f(kind, lo, hi, arrival):
    return Fact(kind,P,C,lo,hi,arrival)

def independent(cards):
    # Inputs of the factorial trial are normalized, same-stage, witnessed facts.
    snapshot = {time:tuple(c for c in cards if c.received in range(time+1)) for time in (5,8)}
    action_results = []
    for facts in snapshot.values():
        worlds = {frozenset(range(x.lo,x.hi+1)) for x in facts if x.kind=='completion'}
        if len(worlds)!=1:
            action_results.append({0:'completion_unknown'}.get(len(worlds),'conflicting_completion'))
        else:
            w,=worlds
            before = w & {0,1,2,3,4}
            after = w - before
            action_results.append({(True,False):'proved_on_time',(False,True):'proved_late',
                                   (True,True):'crosses_action_deadline'}[(bool(before),bool(after))])
    new = {x for x in set(snapshot[8])-set(snapshot[5]) if x.kind=='sensor'}
    classes = set()
    for a in new:
        ticks=set(range(a.lo,a.hi+1))
        signature=(bool(ticks & set(range(6))),bool(ticks & {6,7,8}))
        classes.add({(True,False):'precut_acquisition_received_later',
                     (False,True):'later_acquisition',
                     (True,True):'crosses_sensor_cut'}[signature])
    return Findings(any(c.kind=='sensor' for c in snapshot[5]),tuple(sorted(classes)),*action_results)

class TimeoutTest(TestCase):
    def test_same_arrival_and_distinct_worlds(self):
        sensor=f('sensor',3,3,6)
        ontime=f('completion',3,4,7)
        late=f('completion',6,7,7)
        a=review((sensor,ontime))
        self.assertEqual(a,Findings(False,('precut_acquisition_received_later',),'completion_unknown','proved_on_time'))
        b=review((sensor,late))
        self.assertEqual(b,replace(a,action_at_review='proved_late'))
        self.assertEqual(review((f('completion',4,5,5),)).action_at_cut,'crosses_action_deadline')
        self.assertTrue(review((f('sensor',5,5,5),)).sensor_at_cut)
        self.assertEqual(review((f('completion',4,4,5),)).action_at_cut,'proved_on_time')

    def test_domain_conflicts_and_ignored(self):
        exemplar=f('completion',4,4,5)
        wrong=(replace(exemplar,phase='other'),replace(exemplar,clock='other'),replace(exemplar,warranted=1),
               replace(exemplar,kind='heartbeat'),replace(exemplar,lo=True),
               f('completion',4,6,5),f('completion',5,4,5),f('completion',4,4,9))
        self.assertEqual(review(wrong),review(()))
        self.assertEqual(review((exemplar,exemplar)).action_at_review,'proved_on_time')
        two=review((exemplar,f('completion',5,5,6)))
        self.assertEqual((two.action_at_cut,two.action_at_review),('proved_on_time','conflicting_completion'))
        with self.assertRaises(ValueError): review((),cut=3)
        with self.assertRaises(ValueError): review((),deadline=True)

    def test_independent_worlds_and_snapshots(self):
        times=(0,3,4,5,6,8,9)
        grid=[(a,b,r) for a,b,r in product(times,repeat=3) if a<=b<=r]
        sensors=[None]+[f('sensor',*x) for x in grid]
        actions=[None]+[f('completion',*x) for x in grid]
        n=0
        for s,a in product(sensors,actions):
            rows=tuple(x for x in (s,a) if x is not None)
            self.assertEqual(review(rows),independent(rows),rows)
            n+=1
        self.assertEqual(n,7225)
