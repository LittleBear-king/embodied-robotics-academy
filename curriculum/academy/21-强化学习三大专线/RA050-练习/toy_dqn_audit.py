"""Pure rational audit of a frozen DQN-style update. No environment or training loop."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest

ONLINE = (6, 5, 99)
TARGET = (2, 4, 100)
THETA = (F(1), F(2))
OBS = ((1, 0), (0, 1))
MASK = (0, 1)
REWARD = (0, 1)


def labels(terminal_as_live=False, take_illegal=False, double=False):
    legal = (0, 1, 2) if take_illegal else (0, 1)
    tail = TARGET[max(legal, key=ONLINE.__getitem__)] if double else max(TARGET[i] for i in legal)
    return tuple(r + F(m or terminal_as_live, 2) * tail for m, r in zip(MASK, REWARD))


def dot(a, b):
    return sum(x*y for x,y in zip(a,b))


def grad(theta, y, tickets, correct=True):
    total = sum(tickets)
    out = [F(0), F(0)]
    for x, label, mass in zip(OBS, y, tickets):
        p = F(mass, total)
        w = 1/(2*p) if correct else 1
        for j, xj in enumerate(x):
            out[j] += p*w*(dot(theta,x)-label)*xj
    return tuple(out)


def loss(theta, y):
    return sum((dot(theta,x)-label)**2 for x,label in zip(OBS,y))/4


def diff(theta, y):
    h = F(1,13)
    return tuple((loss(tuple(v+h*(i==j) for i,v in enumerate(theta)), y)
                  -loss(tuple(v-h*(i==j) for i,v in enumerate(theta)), y))/(2*h)
                 for j in range(2))


def report():
    y = labels()
    g = grad(THETA, y, (1, 3))
    w = tuple(v - f/2 for v,f in zip(THETA,g))
    return dict(labels=list(map(str,y)), terminal_bug=list(map(str,labels(terminal_as_live=True))),
                illegal_bug=list(map(str,labels(take_illegal=True))),
                double_labels=list(map(str,labels(double=True))),
                gradient=list(map(str,g)), naive=list(map(str,grad(THETA,y,(1,3),False))),
                next_theta=list(map(str,w)), loss_pair=list(map(str,(loss(THETA,y),loss(w,y)))),
                grid=3**4 * 3**2)


class Tests(unittest.TestCase):
    def test_differential(self):
        for a,b,y,z,pa,pb in product(range(3), repeat=6):
            theta, labels_ = (F(a),F(b)), (F(y),F(z))
            self.assertEqual(grad(theta,labels_,(pa+1,pb+1)),diff(theta,labels_))

    def test_targets(self):
        data=report()
        self.assertEqual(data["labels"],["0","3"])
        self.assertEqual(data["terminal_bug"],["2","3"])
        self.assertEqual(data["illegal_bug"],["0","51"])
        self.assertEqual(data["double_labels"],["0","2"])

    def test_step(self):
        self.assertEqual(report()["next_theta"],["3/4","9/4"])
        self.assertEqual(report()["loss_pair"],["1/2","9/32"])

    def test_cancel(self):
        self.assertEqual(report()["gradient"],["1/2","-1/2"])
        self.assertEqual(report()["naive"],["1/4","-3/4"])

    def test_axis_mutant(self):
        self.assertNotEqual(diff(THETA, labels()), diff(THETA, tuple(reversed(labels()))))

    def test_frozen_target(self):
        self.assertEqual(grad(THETA,labels(),(1,3)),grad(THETA,labels(),(3,1)))
        self.assertNotEqual(grad(THETA,labels(),(1,3),False),grad(THETA,labels(),(3,1),False))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
