"""Exact offline filter-order evidence using arbitrary paper action units."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def clip(x,limit):
    return max(-limit,min(limit,x))


def replay(xs,alpha=F(1,2),limit=6,order="pre",initial=0):
    if not 0<alpha<=1 or limit<=0 or order not in ("pre","post"):
        raise ValueError("invalid paper pipeline")
    state=F(initial)
    if order=="pre" and abs(state)>limit:
        raise ValueError("pre state outside invariant")
    result=[]
    for x in xs:
        if x is None:
            result.append((state,None))
            continue
        state=(1-alpha)*state+alpha*(clip(x,limit) if order=="pre" else x)
        result.append((state,state if order=="pre" else clip(state,limit)))
    return result


PULSE=(12,0,0,0)


class Tests(unittest.TestCase):
    def test_order(self):
        self.assertEqual([u for _,u in replay(PULSE)],[3,F(3,2),F(3,4),F(3,8)])
        self.assertEqual([u for _,u in replay(PULSE,order="post")],[6,3,F(3,2),F(3,4)])
        witness=replay((24,0),order="post")
        self.assertEqual(witness,[(12,6),(6,6)])

    def test_missing(self):
        self.assertEqual(replay((6,None,0)),[(3,3),(3,None),(F(3,2),F(3,2))])
        self.assertEqual(replay((6,0,0))[-1],(F(3,4),F(3,4)))

    def test_restart(self):
        full=replay((6,-6,4,0))
        carried=replay((4,0),initial=full[1][0])
        self.assertEqual(full[2:],carried)
        self.assertNotEqual(full[2:],replay((4,0)))

    def test_invalid(self):
        for kwargs in ({"alpha":0},{"alpha":F(3,2)},{"limit":0},
                       {"order":"missing-policy"},{"initial":7}):
            with self.assertRaises(ValueError):
                replay(PULSE,**kwargs)

    def test_closed_form(self):
        vals=(-12,-6,0,6,12)
        for xs,order,a,initial in product(product(vals,repeat=3),("pre","post"),
                                          (F(1,4),F(1,2),F(1)),(-3,0,3)):
            r=replay(xs,a,6,order,initial)
            ys=tuple(clip(x,6) if order=="pre" else x for x in xs)
            for k,(s,u) in enumerate(r):
                expect=(1-a)**(k+1)*initial+sum(
                    (a*(1-a)**(k-j)*ys[j] for j in range(k+1)),F(0))
                self.assertEqual((s,u),(expect,clip(expect,6)))

    def test_time_partition(self):
        complete=replay((6,),F(3,4))[-1][1]
        self.assertEqual(complete,replay((6,6),F(1,2))[-1][1])
        self.assertNotEqual(complete,replay((6,6),F(3,4))[-1][1])


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps({"contract":"paper-action-filter-v1","tick_ms":10,"unit":"paper action",
            "pre":replay(PULSE),"post":replay(PULSE,order="post"),
            "missing":replay((6,None,0))},default=str,sort_keys=True))
    else:
        unittest.main()
