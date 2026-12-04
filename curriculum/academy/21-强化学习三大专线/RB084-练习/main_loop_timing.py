"""Synthetic release and completion evidence; no clock or device access."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from itertools import product

@dataclass(frozen=True)
class Trace:
    seq: int
    start: int
    read: int
    policy: int
    submit: int
    sample: int
    clock: str = 'paper-ms-v1'
    run: str = 'run-A-v1'

ROWS = (Trace(0,0,1,2,3,-2), Trace(1,15,16,17,18,5),
        Trace(3,30,31,32,33,29), Trace(4,41,42,43,44,37))
ALTERNATE = (ROWS[0], replace(ROWS[1], start=10,read=11,policy=12,submit=13), *ROWS[2:])

def evaluate(rows, drops, n=5, period=10, deadline=6):
    if n < 1 or period < 1 or deadline < 1:
        raise ValueError('contract')
    seen = {r.seq:r for r in rows}
    if (len(seen) != len(rows) or not seen.keys().isdisjoint(drops)
        or not (seen.keys() | drops) <= set(range(n))):
        raise ValueError('identity')
    out = []
    for i in range(n):
        t = i * period
        r = seen.get(i)
        if r is None:
            out.append({'seq':i,'status':'explicit-drop' if i in drops else 'unknown'})
            continue
        if (r.clock != 'paper-ms-v1' or r.run != 'run-A-v1'
            or not r.sample <= r.start <= r.read <= r.policy <= r.submit
            or r.start < t):
            raise ValueError('record')
        out.append({'seq':i,'status':'on-time' if r.submit <= t+deadline else 'late',
                    'wake':r.start-t,'execution':r.submit-r.start,
                    'response':r.submit-t,'age':r.submit-r.sample,
                    'stages':[r.read-r.start,r.policy-r.read,r.submit-r.policy]})
    ok = sum(x['status']=='on-time' for x in out)
    unknown = sum(x['status']=='unknown' for x in out)
    return {'rows':out,'success_count_bounds':[ok,ok+unknown],
            'opportunities':n, 'device_effect_observed':False}

def report():
    return {'synthetic':True, 'overdue':evaluate(ROWS,set()),
            'same-work':evaluate(ALTERNATE,set()),'explicit-drop':evaluate(ROWS,{2})}

class Tests(unittest.TestCase):
    def test_explanation(self):
        a,b = evaluate(ROWS,set()),evaluate(ALTERNATE,set())
        self.assertEqual([r.get('execution') for r in a['rows']],[3,3,None,3,3])
        self.assertEqual([r.get('execution') for r in b['rows']],[3,3,None,3,3])
        self.assertEqual(a['rows'][1],{'seq':1,'status':'late','wake':5,'execution':3,
                                      'response':8,'age':13,'stages':[1,1,1]})
        self.assertEqual(b['rows'][1]['status'],'on-time')
        self.assertEqual(b['rows'][1]['age'],8)
    def test_count_bounds(self):
        self.assertEqual(evaluate(ROWS,set())['success_count_bounds'],[3,4])
        self.assertEqual(evaluate(ALTERNATE,set())['success_count_bounds'],[4,5])
        self.assertEqual(evaluate(ROWS,{2})['success_count_bounds'],[3,3])
    def test_invalid_identity(self):
        for rows, d in ((ROWS,{1}),(ROWS,{5}),(ROWS+ROWS[:1],set())):
            with self.assertRaisesRegex(ValueError,'identity'):
                evaluate(rows,d)
    def test_invalid_semantics(self):
        for r in (replace(ROWS[0], sample=1), replace(ROWS[0], start=-1),
                  replace(ROWS[0], clock='wall'), replace(ROWS[0], run='restart'),
                  replace(ROWS[0],policy=0)):
            with self.assertRaisesRegex(ValueError,'record'):
                evaluate((r,),set())
    def test_independent_ticks(self):
        n = 0
        for delay,length,limit in product(range(8),range(8),range(1,10)):
            row = Trace(1,10+delay,10+delay,10+delay,10+delay+length,0)
            x = evaluate((row,),set(),2,10,limit)['rows'][1]
            allowed = tuple(range(10,10+limit+1))
            self.assertEqual(x['status'], 'on-time' if row.submit in allowed else 'late')
            self.assertEqual(sum(x['stages']),length)
            self.assertEqual(x['response'],x['wake']+x['execution'])
            n += 1
        self.assertEqual(n,576)
    def test_report_contract(self):
        self.assertEqual(evaluate(ROWS,set()),evaluate(ROWS[::-1],set()))
        self.assertTrue(report()['synthetic'])
        self.assertFalse(report()['explicit-drop']['device_effect_observed'])

if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == 'report':
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
