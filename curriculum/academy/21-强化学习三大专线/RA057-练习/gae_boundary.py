"""Exact synthetic GAE arithmetic; no framework, dataset, or environment."""
from dataclasses import dataclass,replace
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class Row:
    reward: int
    value: int
    following: int | None
    boot: bool
    trace: bool


def check(rows):
    for t,row in enumerate(rows):
        if row.boot and row.following is None:
            raise ValueError("missing pre-reset continuation value")
        if row.trace and (not row.boot or t+1==len(rows) or row.following!=rows[t+1].value):
            raise ValueError("invalid trace adjacency")


def backwards(rows,gamma,lam):
    check(rows)
    adv=F(0)
    out=[]
    for row in reversed(rows):
        delta=row.reward-row.value+(gamma*row.following if row.boot else 0)
        adv=delta+(gamma*lam*adv if row.trace else 0)
        out.append(adv)
    return tuple(reversed(out))


def n_step_mixture(rows,gamma,lam):
    check(rows)
    out=[]
    for t,first in enumerate(rows):
        accumulated,mix=F(0),F(0)
        for j in range(t,len(rows)):
            row=rows[j]
            horizon=j-t+1
            accumulated+=gamma**(horizon-1)*row.reward
            n_adv=accumulated-first.value+(gamma**horizon*row.following if row.boot else 0)
            mix+=(1-lam if row.trace else 1)*lam**(horizon-1)*n_adv
            if not row.trace:
                break
        out.append(mix)
    return tuple(out)


BASE=(Row(1,2,3,True,True),Row(2,3,10,True,False),Row(4,1,None,False,False))
G=L=F(1,2)


def texts(xs):
    return list(map(str,xs))


def without_border_guard(rows,gamma,lam):
    """Documented wrong mutation: blindly join rows by physical position."""
    adv=F(0)
    out=[]
    for row in reversed(rows):
        adv=row.reward-row.value+(gamma*row.following if row.boot else 0)+gamma*lam*adv
        out.append(adv)
    return tuple(reversed(out))


def report():
    no_boot=(BASE[0],replace(BASE[1],boot=False),BASE[2])
    reset=(BASE[0],replace(BASE[1],following=100),BASE[2])
    return dict(valid=texts(backwards(BASE,G,L)), no_boot=texts(backwards(no_boot,G,L)),
                reset=texts(backwards(reset,G,L)), cross=texts(without_border_guard(BASE,G,L)),
                endpoints=[texts(backwards(BASE,G,F(i))) for i in (0,1)], grid=3*3*2*3*3)


class Test(unittest.TestCase):
    def test_expansion(self):
        choices=((True,True),(True,False),(False,False))
        for a,b,z,g,lam in product(choices,choices,(False,True),(F(0),G,F(1)),(F(0),L,F(1))):
            rows=(Row(-2,0,3,*a),Row(1,3,1,*b),Row(6,1,7,z,False))
            self.assertEqual(backwards(rows,g,lam),n_step_mixture(rows,g,lam))

    def test_main_report(self):
        self.assertEqual(report()["valid"],["3/2","4","3"])
        self.assertEqual(report()["no_boot"],["1/4","-1","3"])
        self.assertEqual(report()["reset"],["51/4","49","3"])
        self.assertEqual(report()["cross"],["27/16","19/4","3"])

    def test_endpoints(self):
        self.assertEqual(report()["endpoints"],[["1/2","4","3"],["5/2","4","3"]])

    def test_missing_is_not_true_end(self):
        with self.assertRaises(ValueError):
            backwards((Row(1,0,None,True,False),),G,L)
        self.assertEqual(backwards((Row(1,0,None,False,False),),G,L),(1,))

    def test_adjacency_reject(self):
        with self.assertRaises(ValueError):
            backwards((BASE[0],replace(BASE[1],value=99),BASE[2]),G,L)
        with self.assertRaises(ValueError):
            backwards((replace(BASE[0],boot=False),BASE[1]),G,L)

    def test_other_episode_invariance(self):
        changed=BASE[:2]+(replace(BASE[2],reward=900),)
        self.assertEqual(backwards(changed,G,L)[:2],backwards(BASE,G,L)[:2])
        self.assertNotEqual(without_border_guard(changed,G,L)[:2],
                            without_border_guard(BASE,G,L)[:2])


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
