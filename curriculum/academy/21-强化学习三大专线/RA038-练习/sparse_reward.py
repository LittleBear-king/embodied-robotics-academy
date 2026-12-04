"""Exact offline success, credit and potential checks on artificial paths."""
from fractions import Fraction as F
from itertools import product
import math
import json
import sys
import unittest


def ret(rewards, gamma):
    return sum((gamma**i * r for i,r in enumerate(rewards)), F(0))


def shaped(rewards, phi, gamma):
    if len(phi) != len(rewards)+1:
        raise ValueError("unaligned potentials")
    return tuple(r+gamma*v-u for r,u,v in zip(rewards,phi,phi[1:]))


def progress(gamma):
    tab = (F(0),F(0),F(0))
    rows = []
    for _ in range(3):
        tab = (gamma*tab[1],gamma*tab[2],F(1))
        rows.append(tab)
    return rows


def exhaustive():
    n = 0
    for k in range(1,5):
        raw = (0,)*(k-1)+(1,)
        for phi,g in product(product((-2,0,3),repeat=k+1),(F(0),F(1,2),F(1))):
            got = ret(shaped(raw,phi,g),g)-ret(raw,g)
            if got != -phi[0]+g**k*phi[-1]:
                raise ValueError((k,phi,g))
            n += 1
    return n


def report():
    g = F(1,2)
    p = math.prod((F(1,4),)*3)
    raw = (0,0,1)
    f = shaped(raw,(0,2,4,0),g)
    corrupt = shaped(raw,(0,2,4,4),g)
    return {"p_success":p,"three_attempts_any":1-(1-p)**3,
            "discounted_success_return":ret(raw,g),
            "mean_original_return":p*ret(raw,g),
            "sync_td_sweeps":progress(g),
            "shaping_rewards":f,"shaping_return":ret(f,g),
            "bad_terminal_potential_return":ret(corrupt,g),
            "proxy_direct":ret((1,),g),
            "proxy_loop":ret((F(3,4),F(3,4),1),g),
            "oracle_paths":exhaustive()}


class Tests(unittest.TestCase):
    def test_hit(self):
        good = 0
        for path in product(range(4),repeat=3):
            good += int(path == (0,0,0))
        self.assertEqual(F(good,64),report()["p_success"])
        self.assertEqual(report()["three_attempts_any"],F(12097,262144))

    def test_credit(self):
        self.assertEqual(report()["sync_td_sweeps"],
                         [(0,0,1),(0,F(1,2),1),(F(1,4),F(1,2),1)])

    def test_shaping(self):
        a = report()
        self.assertEqual(a["shaping_rewards"],(1,0,-3))
        self.assertEqual(a["shaping_return"],a["discounted_success_return"])
        self.assertEqual(a["bad_terminal_potential_return"],F(3,4))

    def test_proxy(self):
        self.assertEqual(report()["proxy_loop"],F(11,8))
        self.assertGreater(report()["proxy_loop"],report()["proxy_direct"])

    def test_validation(self):
        with self.assertRaises(ValueError):
            shaped((1,), (0,), F(1,2))

    def test_oracle(self):
        self.assertEqual(exhaustive(),1080)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True, default=str))
    else:
        unittest.main()
