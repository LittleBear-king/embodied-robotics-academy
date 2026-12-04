"""Exact offline two-state forward update; no simulation, learning or devices."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class Frame:
    tick:int
    episode:str
    action:int
    signal:int|None
    available:int|None


BASE=(Frame(0,"paper",1,1,0),Frame(1,"paper",0,0,1),
      Frame(2,"paper",0,None,None),Frame(3,"paper",-1,1,3))


def filter_history(rows, episode="paper", prior=F(1,2), change=F(1,4), accuracy=F(3,4)):
    prior,change,accuracy=map(F,(prior,change,accuracy))
    if not 0<=prior<=1 or not 0<=change<=1 or not 0<accuracy<1:
        raise ValueError("invalid paper state model")
    p=prior
    out=[]
    for t,r in enumerate(rows):
        if r.tick!=t or r.episode!=episode or r.action not in (-1,0,1):
            raise ValueError("wrong history identity or grid")
        if t:
            p=(1-change)*p+change*(1-p)
        predicted=p
        if r.signal is None:
            status="missing"
        elif r.available is None or r.available>t:
            status="late-or-unqualified"
        elif r.available<t or r.signal not in ((0,) if not r.action else (-1,1)):
            raise ValueError("wrong available tick or observation alphabet")
        elif not r.action:
            status="noninformative"
        else:
            status="posterior"
            l=accuracy if r.action*r.signal==1 else 1-accuracy
            p=p*l/(p*l+(1-p)*(1-l))
        out.append((predicted,p,status))
    return out


class Tests(unittest.TestCase):
    def test_main(self):
        self.assertEqual([p for _,p,_ in filter_history(BASE)],
                         [F(3,4),F(5,8),F(9,16),F(17,62)])
        self.assertEqual(filter_history(BASE)[-1][0],F(17,32))

    def test_frozen(self):
        self.assertEqual([p for _,p,_ in filter_history(BASE,change=0)],
                         [F(3,4),F(3,4),F(3,4),F(1,2)])

    def test_history_qualification(self):
        x=filter_history(BASE[:-1]+(replace(BASE[-1],available=4),))
        self.assertEqual(x[-1],(F(17,32),F(17,32),"late-or-unqualified"))
        self.assertEqual((x[1][2],x[2][2]),("noninformative","missing"))
        self.assertEqual(filter_history((Frame(0,"new",0,0,0),),"new")[0][1],F(1,2))

    def test_invalid(self):
        for r in (replace(BASE[0],tick=1),replace(BASE[0],episode="stale"),
                  replace(BASE[0],action=2),replace(BASE[0],signal=0)):
            with self.assertRaises(ValueError):
                filter_history((r,))
        with self.assertRaises(ValueError):
            filter_history(BASE,accuracy=1)

    def test_action_semantics(self):
        a=(Frame(0,"paper",1,1,0),)
        b=(Frame(0,"paper",-1,1,0),)
        self.assertEqual((filter_history(a)[0][1],filter_history(b)[0][1]),(F(3,4),F(1,4)))

    def test_path_oracle(self):
        variants=((1,1),(-1,1),(0,0),(1,None))
        for seq,q,r in product(product(variants,repeat=3),(0,F(1,4),F(1,2)),
                               (F(1,4),F(1,2),F(3,4))):
            rows=[Frame(i,"paper",a,y,i if y is not None else None) for i,(a,y) in enumerate(seq)]
            got=filter_history(rows,change=q,accuracy=r)
            for t,(_,posterior,_) in enumerate(got):
                weights={-1:F(0),1:F(0)}
                for path in product((-1,1),repeat=t+1):
                    w=F(1,2)
                    for i,(z,(a,y)) in enumerate(zip(path,seq)):
                        if i:
                            w*=q if z!=path[i-1] else 1-q
                        if a and y is not None:
                            w*=r if a*z==y else 1-r
                    weights[path[-1]]+=w
                self.assertEqual(posterior,weights[1]/sum(weights.values()))


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps({"contract":"paper-adaptive-history-v1","unit":"categorical signs",
                          "adaptive":filter_history(BASE),"frozen":filter_history(BASE,change=0)},
                         default=str,sort_keys=True))
    else:
        unittest.main()
