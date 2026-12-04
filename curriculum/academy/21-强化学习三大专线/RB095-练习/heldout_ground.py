"""Paper terrain holdout only, no generated terrain or robot interface."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product

DEV={'family-dev'}
HELD={'cell1':('family-B','paper-flat'),
      'cell2':('family-C','paper-transition'),
      'cell3':('family-D','paper-direction')}
PLANS={'base','candidate'}

@dataclass(frozen=True)
class Row:
    plan: str
    cell: str
    family: str
    feature: str
    score: int
    veto: bool | None
    epoch: str='paper-eval-v2'
    unit: str='paper-point-v1'
    label: str='display-only'

ROWS = (Row('base','cell1',*HELD['cell1'],4,False),
        Row('candidate','cell1',*HELD['cell1'],8,False),
        Row('base','cell2',*HELD['cell2'],7,False),
        Row('candidate','cell2',*HELD['cell2'],5,True))

def delta_bounds(b,c):
    return (c-b,c-b) if b is not None and c is not None else (
        ((c-10,c) if c is not None else (-b,10-b)) if b is not None or c is not None else (-10,10))

def evaluate(rows):
    keyed={(r.plan,r.cell):r for r in rows}
    if len(keyed)!=len(rows):
        raise ValueError('duplicate')
    for r in rows:
        if (r.plan not in PLANS or r.cell not in HELD or r.family in DEV
            or (r.family,r.feature)!=HELD[r.cell] or r.epoch!='paper-eval-v2'
            or r.unit!='paper-point-v1' or type(r.score) is not int
            or not 0<=r.score<=10 or (r.veto is not None and type(r.veto) is not bool)):
            raise ValueError('frozen-holdout-binding')
    bounds,paired,vetoes,unknown=[],[],[],[]
    for cell in HELD:
        b,c = (keyed.get((s,cell)) for s in ('base','candidate'))
        lo,hi=delta_bounds(b.score if b else None,c.score if c else None)
        bounds.append((lo,hi))
        if b and c:
            paired.append((cell,c.score-b.score))
        if c is None or c.veto is None:
            unknown.append(cell)
        elif c.veto:
            vetoes.append(cell)
    return {'paired':paired,'paired_only_mean':str(F(sum(y for _,y in paired),len(paired))) if paired else None,
            'equal_cell_delta_bound':[str(F(sum(x[j] for x in bounds),len(HELD))) for j in range(2)],
            'candidate_veto':vetoes,'candidate_veto_unknown':unknown,
            'paper_progression':('veto' if vetoes else 'unresolved' if unknown or len(paired)!=len(HELD)
                                 else 'review-note-only'),
            'physical_test_observed':False,'release_authorized':False}

def report():
    alias = tuple(replace(r,label='renamed') for r in ROWS)
    return {'synthetic':True,'frozen':evaluate(ROWS),'renamed_display':evaluate(alias),
            'one_cell':evaluate(ROWS[:2])}

class Tests(unittest.TestCase):
    def test_frozen(self):
        r=report()['frozen']
        self.assertEqual(r['paired'],[('cell1',4),('cell2',-2)])
        self.assertEqual(r['paired_only_mean'],'1')
        self.assertEqual(r['equal_cell_delta_bound'],['-8/3','4'])
        self.assertEqual(r['candidate_veto'],['cell2'])
        self.assertEqual(r['candidate_veto_unknown'],['cell3'])
    def test_single_cell(self):
        r=report()['one_cell']
        self.assertEqual(r['paired_only_mean'],'4')
        self.assertEqual(r['paper_progression'],'unresolved')
    def test_bound_grid(self):
        for b,c in product([None,*range(11)],repeat=2):
            support={y-x for x in (range(11) if b is None else [b])
                         for y in (range(11) if c is None else [c])}
            self.assertEqual(delta_bounds(b,c),(min(support),max(support)))
    def test_frozen_identity(self):
        for r in (replace(ROWS[0],family='family-dev',label='unseen'),
                  replace(ROWS[0],feature='paper-transition'),replace(ROWS[0],unit='mm'),
                  replace(ROWS[0],epoch='old'),replace(ROWS[0],score=11)):
            with self.assertRaises(ValueError):
                evaluate((r,))
        self.assertEqual(evaluate(ROWS),evaluate(ROWS[::-1]))
        self.assertEqual(report()['frozen'],report()['renamed_display'])
    def test_verified_only(self):
        r=tuple(replace(x,veto=False) for x in ROWS)+(
            Row('base','cell3',*HELD['cell3'],1,False),Row('candidate','cell3',*HELD['cell3'],1,False))
        self.assertEqual(evaluate(r)['equal_cell_delta_bound'],['2/3','2/3'])
        self.assertEqual(evaluate(r)['paper_progression'],'review-note-only')
    def test_no_release(self):
        r=report()['frozen']
        self.assertFalse(r['physical_test_observed'])
        self.assertFalse(r['release_authorized'])

if __name__=='__main__':
    if sys.argv[1:]==['report']:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
