"""Offline bounded queues; only synthetic integer arrivals and service."""
from collections import deque
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Trace:
    consumed: tuple
    dropped: tuple
    rejected: tuple
    limited: tuple
    pending: tuple


def play(policy, capacity=2, end=4):
    if policy not in ("drop_old", "reject_new", "limit") or capacity < 1 or not 0 <= end <= 4:
        raise ValueError("invalid scenario")
    queue = deque()
    consumed, dropped, rejected, limited = [], [], [], []
    arrivals = (("A","B","C"),("D","E"),("F",),(),())
    for tick, batch in enumerate(arrivals[:end+1]):
        for i, label in enumerate(batch):
            record = label, tick
            if policy == "limit" and i:
                limited.append(label)
                continue
            if len(queue) == capacity:
                if policy == "drop_old":
                    dropped.append(queue.popleft()[0])
                else:
                    rejected.append(label)
                    continue
            queue.append(record)
        if tick in (1,2,3,4) and queue:
            label, born = queue.popleft()
            consumed.append((label,tick,tick-born))
    return Trace(*(tuple(x) for x in (consumed,dropped,rejected,limited,queue)))


class Tests(unittest.TestCase):
    def test_drop(self):
        self.assertEqual(play("drop_old"), Trace((("D",1,0),("E",2,1),("F",3,1)),
                                               ("A","B","C"),(),(),()))

    def test_reject(self):
        self.assertEqual(play("reject_new"),Trace((("A",1,1),("B",2,2),("F",3,1)),
                                                (),("C","D","E"),(),()))

    def test_limit(self):
        self.assertEqual(play("limit"),Trace((("A",1,1),("D",2,1),("F",3,1)),
                                            (),(),("B","C","E"),()))

    def test_limit_not_capacity(self):
        t = play("limit",1)
        self.assertEqual((t.limited,t.rejected), (("B","C","E"),("D",)))

    def test_conservation(self):
        for policy in ("drop_old","reject_new","limit"):
            for end, expected in ((1,"ABCDE"),(4,"ABCDEF")):
                t = play(policy,end=end)
                self.assertCountEqual([s[0] for s in t.consumed + t.pending] +
                                      list(t.dropped+t.rejected+t.limited),list(expected))

    def test_pending_not_rejection(self):
        t = play("drop_old",end=1)
        self.assertEqual(t.pending, (("E",1),))
        self.assertNotIn("E", t.dropped+t.rejected+t.limited)

    def test_invalid(self):
        for p,c in (("unchecked",2),("limit",0)):
            with self.assertRaises(ValueError):
                play(p,c)


if __name__ == "__main__":
    unittest.main(verbosity=2)
