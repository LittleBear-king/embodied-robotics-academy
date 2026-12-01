"""Symbolic tick accounting; not a real timing or allocator benchmark."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Entry:
    due: int
    start: int
    finish: int
    alloc: int


def play(preallocated=False, interference=True):
    bursts = {2: 4, 5: 2}
    interruptions = {3: 3, 5: 2}
    end = 0
    trace = []
    for i in range(8):
        due = i*4
        start = max(due, end) + (interruptions.get(i,0) if interference else 0)
        alloc = 0 if preallocated else bursts.get(i,0)
        end = start + 2 + alloc
        trace.append(Entry(due,start,end,alloc))
    return tuple(trace)


def deadline(report):
    return tuple(e.due//4 for e in report if e.finish > e.due+4)


class Checks(unittest.TestCase):
    def test_audit(self):
        a=play()
        self.assertEqual(tuple((e.start,e.finish) for e in a),
                         ((0,2),(4,6),(8,14),(17,19),(19,21),(23,27),(27,29),(29,31)))
        self.assertEqual(deadline(a),(2,3,4,5,6))

    def test_preallocate(self):
        p=play(True)
        self.assertEqual(tuple(e.finish-e.due for e in p),(2,2,2,5,3,4,2,2))
        self.assertEqual(deadline(p),(3,))
        self.assertEqual(sum(e.alloc for e in p),0)

    def test_alloc_residual_control(self):
        self.assertEqual(max(e.finish-e.due for e in play(True,False)),2)
        self.assertGreater(max(e.finish-e.due for e in play(True)),2)
        self.assertEqual(deadline(play(False,False)),(2,))

    def test_invariants(self):
        for p in (False,True):
            for s in (False,True):
                rows=play(p,s)
                self.assertEqual(sum(e.finish-e.start-e.alloc for e in rows),16)
                for previous,current in zip(rows,rows[1:]):
                    self.assertGreaterEqual(current.start,previous.finish)
                    self.assertGreaterEqual(current.start,current.due)
                self.assertEqual(rows[5].finish==rows[5].due+4, p == s)


if __name__ == "__main__":
    unittest.main(verbosity=2)
