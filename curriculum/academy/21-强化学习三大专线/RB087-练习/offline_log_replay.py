"""Replay a paper observer only: no ROS, bag publication, device or live clock."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from itertools import permutations, product

@dataclass(frozen=True)
class Record:
    index: int
    name: str
    source_ms: int
    inbox_ms: int
    kind: str
    epoch: str = 'paper-run-v2'
    units: str = 'paper-ms-v1'

ROWS = (Record(0,'open',0,0,'open'),
        Record(1,'request-A',8,9,'query'),
        Record(2,'barrier',5,10,'freeze'),
        Record(3,'request-B',11,11,'query'))
KINDS = {'open','query','freeze','recover'}

def replay(rows, mode='inbox', expected_count=4):
    if mode not in ('inbox','source') or type(expected_count) is not int or expected_count < 1:
        raise ValueError('settings')
    if (len({r.index for r in rows}) != len(rows)
        or len({r.name for r in rows}) != len(rows)):
        raise ValueError('identity')
    for r in rows:
        if (type(r.index) is not int or not 0 <= r.index < expected_count
            or not r.name or r.epoch != 'paper-run-v2' or r.units != 'paper-ms-v1'
            or r.kind not in KINDS
            or type(r.source_ms) is not int or type(r.inbox_ms) is not int
            or not 0 <= r.source_ms <= r.inbox_ms
            or (r.index == 0) != (r.kind == 'open')):
            raise ValueError('record')
    intake = sorted(rows,key=lambda r:r.index)
    if any(a.inbox_ms>b.inbox_ms for a,b in zip(intake,intake[1:])):
        raise ValueError('inbox-order')
    holes = sorted(set(range(expected_count)) - {r.index for r in rows})
    if mode == 'source' and holes:
        return {'mode':mode,'holes':holes,'decisions':[], 'end':'unknown',
                'device_effect_observed':False}
    ordered = intake if mode == 'inbox' else sorted(rows,key=lambda r:(r.source_ms,r.index))
    state, seen, out = 'unknown', 0, []
    for row in ordered:
        if mode == 'inbox' and row.index != seen:
            state = 'unknown'
        if row.kind in ('freeze','recover','open'):
            state = 'frozen' if row.kind=='freeze' else 'clear'
        else:
            out.append([row.name,state])
        seen = row.index+1
    if mode == 'inbox' and seen < expected_count:
        state = 'unknown'
    return {'mode':mode,'holes':holes,'decisions':out,'end':state,
            'device_effect_observed':False}

def report():
    return {'synthetic':True, 'inbox':replay(ROWS),
            'source':replay(ROWS,'source'),
            'gap_inbox':replay(ROWS[:2]+ROWS[3:]),
            'gap_source':replay(ROWS[:2]+ROWS[3:],'source')}

class Tests(unittest.TestCase):
    def test_earlier_difference(self):
        r = report()
        self.assertEqual(r['inbox']['decisions'],[['request-A','clear'],['request-B','frozen']])
        self.assertEqual(r['source']['decisions'],[['request-A','frozen'],['request-B','frozen']])
        self.assertEqual(r['inbox']['end'],r['source']['end'])
    def test_holes(self):
        r = report()
        self.assertEqual(r['gap_inbox']['holes'],[2])
        self.assertEqual(r['gap_inbox']['decisions'][-1],['request-B','unknown'])
        self.assertEqual(r['gap_source']['decisions'],[])
        self.assertEqual(replay(ROWS[:-1])['end'],'unknown')
        self.assertEqual(replay(ROWS[1:])['decisions'][0],['request-A','unknown'])
        fixed=replace(ROWS[3],kind='recover')
        self.assertEqual(replay(ROWS[:2]+(fixed,))['end'],'clear')
    def test_permutations(self):
        for p in permutations(ROWS):
            for mode in ('inbox','source'):
                self.assertEqual(replay(p,mode),replay(ROWS,mode))
    def test_independent_grid(self):
        n=0
        for req_src,stop_src,rx1,rx2 in product(range(1,5),range(1,5),range(4,8),range(7,11)):
            if rx1>rx2:
                continue
            r = (ROWS[0],replace(ROWS[1],source_ms=req_src,inbox_ms=rx1),
                 replace(ROWS[2],source_ms=stop_src,inbox_ms=rx2),ROWS[3])
            a = replay(r)['decisions'][0][1]
            b = replay(r,'source')['decisions'][0][1]
            self.assertEqual((a,b),('clear','frozen' if stop_src<req_src else 'clear'))
            n+=1
        self.assertEqual(n,256)
    def test_binding_and_grammar(self):
        first=ROWS[0]
        for rows in (ROWS+ROWS[:1],(replace(first,kind='freeze'),), (replace(first,epoch='old'),),
                     (replace(first,units='seconds'),),(replace(first,inbox_ms=-1),),
                     (replace(ROWS[2],inbox_ms=8),ROWS[1]),(replace(first,kind='!'),)):
            with self.assertRaises(ValueError):
                replay(rows)
    def test_lab_boundary(self):
        for k,v in report().items():
            if k != 'synthetic':
                self.assertFalse(v['device_effect_observed'])

if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == 'report':
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
