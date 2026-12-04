"""Finite exact REINFORCE estimands; no real policy, sampling or training."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest

G = F(1, 2)
P = F(1, 3)


def paths(p, stop=-1, miss=-2, hit=4):
    return (((0,), (stop,), 1-p),
            ((1, 0), (0, miss), p*(1-p)),
            ((1, 1), (0, hit), p*p))


def returns(reward, gamma, complete=True):
    if not complete:
        raise ValueError("unknown tail for the frozen complete-episode objective")
    g = F(0)
    out = []
    for r in reversed(reward):
        g = r+gamma*g
        out.append(g)
    return tuple(reversed(out))


def estimand(p, gamma, stop=-1, miss=-2, hit=4, method="sum"):
    value = F(0)
    for action, reward, prob in paths(p,stop,miss,hit):
        tail = returns(reward,gamma)
        steps = tuple(gamma**t * (a-p) * z for t,(a,z) in enumerate(zip(action,tail)))
        total = sum(steps)
        if method == "length":
            total /= len(steps)
        elif method == "no_outer":
            total = sum((a-p)*z for a,z in zip(action,tail))
        elif method == "full":
            total = sum(a-p for a in action)*tail[0]
        elif method != "sum":
            raise ValueError("unknown estimand")
        value += prob * total
    return value


def reference(p,gamma,stop,miss,hit):
    def objective(q):
        return stop+(gamma*miss-stop)*q+gamma*(hit-miss)*q*q
    h=F(1,29)
    return (objective(p+h)-objective(p-h))/(2*h)*p*(1-p)


def report():
    methods = {m: str(estimand(P,G,method=m)) for m in ("sum","length","no_outer","full")}
    quarter = F(1,4)
    return dict(exact=methods, quarter=[str(estimand(quarter,G,method="length")),
                                        str(estimand(quarter,G)/(1+quarter))],
                return_success=list(map(str,returns((0,4),G))),
                grid=4*3*3**3)


class Test(unittest.TestCase):
    def test_grid(self):
        for p,g,a,b,c in product((F(1,4),F(1,3),F(1,2),F(3,4)), (F(0),G,F(1)),
                                  (-2,0,3),(-3,0,2),(-1,1,4)):
            v=reference(p,g,a,b,c)
            self.assertEqual(estimand(p,g,a,b,c),v)
            self.assertEqual(estimand(p,g,a,b,c,method="full"),v)

    def test_counterexamples(self):
        self.assertEqual(report()["exact"],{"sum":"4/9","full":"4/9","length":"1/3","no_outer":"2/3"})
        self.assertEqual(report()["quarter"],["15/64","9/40"])

    def test_returns(self):
        self.assertEqual(returns((0,-2),G),(-1,-2))
        self.assertEqual(returns((0,4),G),(2,4))
        self.assertEqual(returns((-1,),G),(-1,))

    def test_unknown_tail(self):
        with self.assertRaises(ValueError):
            returns((0,),G,complete=False)
        self.assertEqual(returns((0,),G,complete=True),(0,))

    def test_no_reward_at_second(self):
        self.assertEqual(estimand(P,F(0)),F(2,9))
        self.assertNotEqual(estimand(P,F(0),method="no_outer"),F(2,9))

    def test_path_weights(self):
        self.assertEqual(tuple(p for _,_,p in paths(P)),(F(2,3),F(2,9),F(1,9)))
        self.assertEqual(sum(p for _,_,p in paths(P)),1)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
