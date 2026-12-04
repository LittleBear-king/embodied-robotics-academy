"""Deterministic tape demonstration; not a random-generator implementation."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest

TAPE = (0,1,1,0,1,0,0)


def cursor_run(bits, diagnostic=None):
    it = iter(bits)
    env, policy = [], []
    for step in range(3):
        env.append(next(it))
        policy.append(next(it))
        if step == diagnostic:
            next(it)
    return tuple(env),tuple(policy)


def positions(bits, diagnostic=None):
    return tuple(tuple(bits[2*i+j+int(diagnostic is not None and diagnostic < i)]
                       for i in range(3)) for j in (0,1))


def named_run(env, policy, diagnostics, diagnostic=None):
    if diagnostic is not None:
        _ = diagnostics[diagnostic]
    return tuple(env[:3]),tuple(policy[:3])


def exhaustive():
    n = 0
    for bits, position in product(product((0,1),repeat=7),(0,1,2)):
        if cursor_run(bits,position) != positions(bits,position):
            raise ValueError((bits,position))
        n += 1
    return n


def variance(values):
    m = F(sum(values),len(values))
    return sum(((x-m)**2 for x in values),F(0))/len(values)


def factors():
    matrix = [[10+2*e+p+3*e*p for p in (-1,1)] for e in (-1,1)]
    within = sum((variance(row) for row in matrix),F(0))/2
    between = variance([F(sum(row),2) for row in matrix])
    total = variance([n for row in matrix for n in row])
    return matrix, within, between, total


def finite_quota(slots):
    # One fixed closing-event per slot: (has_monitor, step_rewards, episode_info).
    mode = slots[0][0]
    counts, rewards = [], []
    for _, steps, info in slots:
        accepted = not mode or info is not None
        counts.append(int(accepted))
        if accepted:
            rewards.append(info if mode else sum(steps))
    return counts,rewards,all(counts)


def report():
    env, policy = cursor_run(TAPE)
    m,u = (True,(3,5),4), (False,(1,2),None)
    return {"common_base":(env,policy),"diagnostic_in_common":cursor_run(TAPE,0),
            "diagnostic_in_own_stream":named_run(env,policy,(1,1,1),0),
            "factor_table_within_between_total":factors(),
            "quota_monitor_first":finite_quota((m,u)),
            "quota_unmonitored_first":finite_quota((u,m)),
            "oracle_cases":exhaustive()}


class Tests(unittest.TestCase):
    def test_shared(self):
        r = report()
        self.assertEqual(r["common_base"],((0,1,1),(1,0,0)))
        self.assertEqual(r["diagnostic_in_common"],((0,0,0),(1,1,0)))

    def test_named(self):
        r = report()
        self.assertEqual(r["diagnostic_in_own_stream"],r["common_base"])

    def test_interaction(self):
        m,within,between,total= factors()
        self.assertEqual((m,within,between,total),([[10,6],[8,16]],10,4,14))
        self.assertEqual(within+between,total)

    def test_quota(self):
        r = report()
        self.assertEqual(r["quota_monitor_first"],([1,0],[4],False))
        self.assertEqual(r["quota_unmonitored_first"],([1,1],[3,8],True))

    def test_short_tape(self):
        with self.assertRaises(StopIteration):
            cursor_run((0,1))

    def test_oracle(self):
        self.assertEqual(exhaustive(),384)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True, default=str))
    else:
        unittest.main()
