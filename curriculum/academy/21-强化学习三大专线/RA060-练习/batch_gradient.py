"""Exact finite audit of a frozen synthetic actor batch and critic targets."""
from dataclasses import dataclass,replace
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class Row:
    p: F
    a: int
    advantage: F
    value: F
    valid: bool = True


BATCH=(Row(F(1,4),1,F(3,2),F(2)),Row(F(1,2),0,F(4),F(3)),
       Row(F(1,2),1,F(99),F(0),False))


def grads(rows):
    selected=[x for x in rows if x.valid]
    if not selected:
        raise ValueError("no valid rows")
    n=len(selected)
    return (sum((x.a-x.p)*x.advantage for x in selected)/n,
            -sum(x.advantage for x in selected)/n)


def surrogate(rows,h):
    selected=[x for x in rows if x.valid]
    # Local affine chart with same tangent as a logistic head at the anchor.
    n=len(selected)
    actor=critic=F(0)
    for x in selected:
        old=x.p if x.a else 1-x.p
        p_new=x.p+h*x.p*(1-x.p)
        chosen=p_new if x.a else 1-p_new
        actor+=x.advantage*chosen/old
        target=x.value+x.advantage
        critic+=(x.value+h-target)**2/2
    return actor/n,critic/n


def finite(rows):
    h=F(1,17)
    return tuple((x-y)/(2*h) for x,y in zip(surrogate(rows,h),surrogate(rows,-h)))


def paper_gae():
    # Only handcrafted segment: authentic pre-reset next value=10.
    g=l=F(1,2)
    end=2-3+g*10
    start=1-2+g*3+g*l*end
    return start,end


def report():
    live=BATCH[:2]
    a,c=grads(BATCH)
    avg=sum(r.advantage for r in live)/len(live)
    centered=tuple(replace(r,advantage=r.advantage-avg) for r in live)
    wrong_order=(replace(live[0],advantage=live[1].advantage),
                 replace(live[1],advantage=live[0].advantage))
    return dict(adv=list(map(str,paper_gae())), actor=str(a),critic=str(c),
                finite=list(map(str,finite(BATCH))),
                copied_targets=list(map(str,(r.value+r.advantage for r in live))),
                include_padding=str(grads(tuple(replace(r,valid=True) for r in BATCH))[0]),
                wrong_divisor=str(a*F(2,3)),
                centered_policy=str(grads(centered)[0]),
                swapped_action_alignment=str(grads(wrong_order)[0]),grid=3**2*2**2*3**2)


class Test(unittest.TestCase):
    def test_finite_grid(self):
        probs=(F(1,4),F(1,2),F(3,4))
        for p,q,a,b,x,y in product(probs,probs,(0,1),(0,1),(-2,0,1),(-2,0,1)):
            rows=(Row(p,a,F(x),F(2)),Row(q,b,F(y),F(3)),BATCH[-1])
            self.assertEqual(grads(rows),finite(rows))

    def test_main_report(self):
        self.assertEqual(report()["adv"],["3/2","4"])
        self.assertEqual(report()["finite"],["-7/16","-11/4"])
        self.assertEqual(report()["copied_targets"],["7/2","7"])

    def test_padding(self):
        self.assertEqual(grads(BATCH[:2]),grads(BATCH))
        self.assertEqual(report()["include_padding"],"389/24")
        self.assertEqual(report()["wrong_divisor"],"-7/24")

    def test_wrong_association(self):
        self.assertEqual(report()["swapped_action_alignment"],"9/8")
        self.assertEqual(report()["centered_policy"],"-25/32")

    def test_no_valid_rows(self):
        with self.assertRaises(ValueError):
            grads((BATCH[-1],))

    def test_joint_permutation(self):
        self.assertEqual(grads(tuple(reversed(BATCH))),grads(BATCH))


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
