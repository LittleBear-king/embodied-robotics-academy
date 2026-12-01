"""Invented board counters; never obtains hardware data."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Stats:
    state: tuple
    work: tuple
    leftover: int


def play(temp, bandwidth, cache, *, thermal=True):
    if not (len(temp) == len(bandwidth) == len(cache)):
        raise ValueError("unequal trace lengths")
    if any(v < 0 for v in bandwidth+cache):
        raise ValueError("negative capacity")
    pending=0
    state,work=[],[]
    for t,b,c in zip(temp,bandwidth,cache):
        pending+=3
        cpu=1 if thermal and t>=80 else 3
        used=min(cpu,b,c,pending)
        state.append((cpu,b,c,pending))
        work.append(used)
        pending-=used
    return Stats(tuple(state),tuple(work),pending)


def causes(s):
    labels=("cpu","bandwidth","memory","demand")
    return tuple(tuple(label for label,v in zip(labels,row) if v==min(row)) for row in s.state)


HOT=(60,70,80,82,74,69)
FULL=(3,)*6


class Tests(unittest.TestCase):
    def test_hot_baseline_counterfactual(self):
        hot=play(HOT,FULL,FULL)
        cool=play(HOT,FULL,FULL,thermal=False)
        self.assertEqual(hot.work,(3,3,1,1,3,3))
        self.assertEqual(cool.work,(3,)*6)
        self.assertEqual((hot.leftover,cool.leftover),(4,0))

    def test_distinct_causes_equal_work(self):
        hot=play(HOT,FULL,FULL)
        b=play(HOT,(3,3,1,1,3,3),FULL,thermal=False)
        c=play(HOT,FULL,(3,3,1,1,3,3),thermal=False)
        self.assertEqual(hot.work,b.work)
        self.assertEqual(b.work,c.work)
        self.assertEqual(tuple(causes(x)[2] for x in (hot,b,c)),
                         (("cpu",),("bandwidth",),("memory",)))

    def test_joint_restriction(self):
        b=(3,3,1,2,3,3)
        t=play(HOT,b,FULL)
        self.assertEqual(causes(t)[2],("cpu","bandwidth"))
        self.assertEqual(play(HOT,b,FULL,thermal=False).work, (3,3,1,2,3,3))

    def test_conservation_and_residue(self):
        t=play(HOT,FULL,FULL)
        self.assertEqual(sum(t.work)+t.leftover,18)
        self.assertEqual(t.state[-1],(3,3,3,7))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            play(HOT,FULL,())
        with self.assertRaises(ValueError):
            play(HOT,FULL,(-1,)*6)


if __name__=="__main__":
    unittest.main(verbosity=2)
