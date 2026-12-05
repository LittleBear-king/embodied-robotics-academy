from dataclasses import replace
from fractions import Fraction as Q
from itertools import product
from statistics import mean, median
from unittest import TestCase
from paper_maintenance import Round, Weekly, groups

REFS={'A':(100,20),'B':(110,25)}
CASES=(
 Round('w1','A','a',100,20,True,True,True),
 Round('w1','A','b',101,21,True,True,False),
 Round('w1','A','c',99,None,True,True,None),
 Round('w1','A','d',None,20,True,False,None),
 Round('w2','A','a',102,22,True,True,True),
 Round('w2','A','b',103,22,True,True,False),
 Round('w2','A','c',102,23,True,True,False),
 Round('w2','A','d',None,None,True,None,None),
 Round('w2','B','a',110,25,False,None,None),
)

def independent(rows,base):
    index={r.key:r for r in rows}
    validhome, validgap = ({r.key for r in rows if x(r) is not None}
                            for x in (lambda r:r.home,lambda r:r.gap))
    hh=[Q(index[k].home)-base[0] for k in validhome]
    gg=[Q(index[k].gap)-base[1] for k in validgap]
    attempts={r.key for r in rows if r.tried}
    pos={r.key for r in rows if r.declares_held is True}
    no_decl={k for k in attempts if index[k].declares_held is None}
    matches={k for k in pos if index[k].independently_held is True}
    fails={k for k in pos if index[k].independently_held is False}
    undecided=pos-matches-fails
    fractions=[Q(len(fails)+sum(bits),len(pos)) for bits in product((0,1),repeat=len(undecided))] if pos else []
    return Weekly(len(rows),len(hh),mean(hh) if hh else None,max(map(abs,hh)) if hh else None,
                  len(gg),median(gg) if gg else None,max(map(abs,gg)) if gg else None,
                  len(attempts),len(no_decl),len(pos),len(matches),len(fails),len(undecided),
                  Q(len(fails),len(matches|fails)) if matches|fails else None,
                  (min(fractions),max(fractions)) if fractions else None)

class Maintenance(TestCase):
    def test_week_fixture(self):
        report=groups(CASES,REFS)
        a,b,c=report['w1','A'],report['w2','A'],report['w2','B']
        self.assertEqual((a.home_mean,a.home_abs_max,a.gap_median),(Q(0),1,Q(0)))
        self.assertEqual((b.home_mean,b.home_abs_max,b.gap_median),(Q(7,3),3,Q(2)))
        self.assertEqual((a.false_among_judged,a.false_among_positive_bounds),(Q(1,2),(Q(1,3),Q(2,3))))
        self.assertEqual((b.false_among_judged,b.false_among_positive_bounds),(Q(2,3),(Q(2,3),Q(2,3))))
        self.assertEqual((b.unknown_declaration,c.home_mean,c.gap_median,c.false_among_judged),(1,Q(0),Q(0),None))
        self.assertEqual(groups(reversed(CASES),REFS),report)

    def test_validate_boundaries(self):
        a=CASES[0]
        for row in (replace(a,key='bad1',home=True),replace(a,key='bad2',declares_held=1),
                    replace(a,key='bad3',config='old'),replace(a,key='bad4',tried=False),a):
            with self.assertRaises(ValueError): groups((a,row),REFS)
        self.assertEqual(groups((),REFS),{})
        with self.assertRaises(ValueError): groups((a,),{'A':(True,20)})

    def test_independent_week_worlds(self):
        choices=[(False,None,None)]+list(product((True,),(True,False,None),(True,False,None)))
        n=0
        for (ah,ag),(bh,bg),ad,bd in product(product((None,99,102),(None,20,22)),
                                            product((None,99,102),(None,20,22)),choices,choices):
            rr=(Round('w','A','a',ah,ag,*ad),Round('w','A','b',bh,bg,*bd))
            self.assertEqual(groups(rr,REFS)['w','A'],independent(rr,REFS['A']))
            n+=1
        self.assertEqual(n,8100)
