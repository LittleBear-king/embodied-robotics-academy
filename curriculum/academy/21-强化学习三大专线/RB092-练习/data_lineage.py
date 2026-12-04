"""Synthetic lineage arithmetic and group split audit only."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import product

@dataclass(frozen=True)
class Row:
    ident: str
    op: str
    parents: tuple
    unit: str
    value: Fraction
    group: str | None = None
    version: str = 'paper-schema-v2'

ROWS = (
    Row('a1','raw-v1',(),'paper-mm',Fraction(10),'scene-A'),
    Row('a2','raw-v1',(),'paper-mm',Fraction(30),'scene-A'),
    Row('b1','raw-v1',(),'paper-mm',Fraction(20),'scene-B'),
    Row('a-m','mm-to-m-v1',('a1',),'paper-m',Fraction(1,100)),
    Row('b-copy','copy-v1',('b1',),'paper-mm',Fraction(20)),
    Row('a-b','mean-v1',('a2','b1'),'paper-mm',Fraction(25)),
)
ROOTS={'a1':'scene-A','a2':'scene-A','b1':'scene-B'}

def lineage(rows):
    table={r.ident:r for r in rows}
    if len(table)!=len(rows):
        raise ValueError('duplicate')
    done, active = {},set()
    def visit(k):
        if k in active:
            raise ValueError('cycle')
        if k in done:
            return done[k]
        if k not in table:
            raise ValueError('missing-parent')
        r=table[k]
        if r.version!='paper-schema-v2' or not isinstance(r.value,Fraction):
            raise ValueError('schema')
        active.add(k)
        if r.op=='raw-v1':
            if r.parents or r.ident not in ROOTS or r.group!=ROOTS[r.ident] or r.unit!='paper-mm':
                raise ValueError('root')
            v,g,s = r.value,{r.group},{r.ident}
        else:
            if r.group is not None or len(r.parents)!=len(set(r.parents)):
                raise ValueError('parent-binding')
            p = [visit(name) for name in r.parents]
            g=set().union(*(x[1] for x in p))
            s=set().union(*(x[2] for x in p))
            pu=[table[name].unit for name in r.parents]
            if r.op=='copy-v1' and len(p)==1 and r.unit==pu[0]:
                v=p[0][0]
            elif r.op=='mm-to-m-v1' and pu==['paper-mm'] and r.unit=='paper-m':
                v=p[0][0]/1000
            elif r.op=='mean-v1' and pu==['paper-mm','paper-mm'] and r.unit=='paper-mm':
                v=(p[0][0]+p[1][0])/2
            else:
                raise ValueError('transform')
            if v!=r.value:
                raise ValueError('derived-value')
        active.remove(k)
        done[k]=(v,g,s)
        return done[k]
    for k in table:
        visit(k)
    return done

def compare(rows, train, held):
    info=lineage(rows)
    if (len(set(train))!=len(train) or len(set(held))!=len(held)
        or not (set(train)|set(held))<=info.keys()):
        raise ValueError('split')
    a=set().union(*(info[k][1] for k in train))
    b=set().union(*(info[k][1] for k in held))
    return {'common_names':sorted(set(train)&set(held)), 'common_groups':sorted(a&b),
            'paper_split':('group-conflict' if a&b else 'paper-separated' if train and held
                           else 'coverage-unknown'),'synthetic':True,'model_or_device_run':False}

def report():
    nodes=lineage(ROWS)
    return {'separate':compare(ROWS,('a-m',),('b-copy',)),
            'same-group-not-same-root':compare(ROWS,('a-m',),('a2',)),
            'mixed-ancestor':compare(ROWS,('a-m',),('a-b',)),
            'empty-test':compare(ROWS,('a-m',),()),
            'values':{k:[str(v),sorted(g),sorted(s)] for k,(v,g,s) in nodes.items()}}

class Tests(unittest.TestCase):
    def test_value_and_graph(self):
        r=report()
        self.assertEqual(r['values']['a-m'],['1/100',['scene-A'],['a1']])
        self.assertEqual(r['values']['a-b'],['25',['scene-A','scene-B'],['a2','b1']])
    def test_split(self):
        r=report()
        self.assertEqual(r['separate']['paper_split'],'paper-separated')
        self.assertEqual(r['same-group-not-same-root']['common_groups'],['scene-A'])
        self.assertEqual(r['mixed-ancestor']['common_names'],[])
        self.assertEqual(r['mixed-ancestor']['common_groups'],['scene-A'])
        self.assertEqual(r['empty-test']['paper_split'],'coverage-unknown')
    def test_independent_enumeration(self):
        bits=tuple(product((False,True),repeat=len(ROWS)))
        literal=(1,1,2,1,2,3)
        for train,held in product(bits,repeat=2):
            r=compare(ROWS,tuple(x.ident for x,p in zip(ROWS,train) if p),
                      tuple(x.ident for x,p in zip(ROWS,held) if p))
            expected=any(t and h and (x&y) for t,x in zip(train,literal) for h,y in zip(held,literal))
            self.assertEqual(r['paper_split']=='group-conflict',expected)
        self.assertEqual(len(bits)**2,4096)
    def test_order_and_scope(self):
        self.assertEqual(lineage(ROWS),lineage(ROWS[::-1]))
        self.assertFalse(report()['separate']['model_or_device_run'])
    def test_bad_materials(self):
        a=ROWS[3]
        for replacement in (replace(a,parents=('absent',)),replace(a,parents=(a.ident,)),
            replace(a,value=Fraction(10)),replace(a,unit='paper-mm'),
            replace(a,version='old'),replace(a,group='scene-B')):
            with self.assertRaises(ValueError):
                lineage((*ROWS[:3],replacement,*ROWS[4:]))
    def test_root_binding_and_duplicate(self):
        with self.assertRaisesRegex(ValueError,'root'):
            lineage((replace(ROWS[0],group='scene-B'),*ROWS[1:]))
        with self.assertRaisesRegex(ValueError,'duplicate'):
            lineage(ROWS+ROWS[:1])

if __name__=='__main__':
    if sys.argv[1:]==['report']:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
