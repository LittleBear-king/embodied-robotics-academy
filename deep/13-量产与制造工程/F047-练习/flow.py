"""Deterministic paper event schedule; no physical production interfaces."""
import sys
import unittest
from dataclasses import dataclass

JOBS = ("A",)*4 + ("B",)*4


@dataclass(frozen=True)
class Row:
    ident: int
    variant: str
    done_a: int
    arrive_b: int
    start_setup_b: int
    start_b: int
    done_b: int


def flow(batch, transfer, sequence=JOBS):
    if batch < 1 or transfer < 0:
        raise ValueError("invalid virtual policy")
    ta = tb = truck = 0
    prev_a = prev_b = None
    rows = []
    changes = [0,0]
    moves = 0
    for first in range(0,len(sequence),batch):
        group = []
        for i,v in enumerate(sequence[first:first+batch],first):
            if prev_a is not None and v != prev_a:
                ta += 4
                changes[0] += 1
            ta += 2
            prev_a = v
            group.append((i,v,ta))
        truck = max(truck, ta)+transfer
        moves += 1
        for i,v,done_a in group:
            setup_start = max(tb,truck)
            setup_duration = 0
            if prev_b is not None and v != prev_b:
                setup_duration = 3
                changes[1] += 1
            start = setup_start+setup_duration
            tb = start+3
            prev_b = v
            rows.append(Row(i,v,done_a,truck,setup_start,start,tb))
    return rows, tuple(changes), moves


def stats(rows):
    if not rows:
        return None,None,0,0
    finish = rows[-1].done_b
    post_a = sum(r.done_b-r.done_a for r in rows)
    # Independently useful decomposition: storage+transport, queue, setup, work.
    pieces = tuple(sum(f(r) for r in rows) for f in (
        lambda r:r.arrive_b-r.done_a,
        lambda r:r.start_setup_b-r.arrive_b,
        lambda r:r.start_b-r.start_setup_b,
        lambda r:r.done_b-r.start_b))
    assert sum(pieces)==post_a
    return rows[0].done_b,finish,post_a,pieces


class Tests(unittest.TestCase):
    def test_hand_two_each_first_variant(self):
        rows,change,moves=flow(2,1,("A","A","B","B"))
        self.assertEqual([(r.done_a,r.arrive_b,r.start_b,r.done_b) for r in rows],
                         [(2,5,5,8),(4,5,8,11),(10,13,16,19),(12,13,19,22)])
        self.assertEqual((change,moves),((1,1),2))

    def test_small_batch_and_transfer_tradeoff(self):
        self.assertLess(stats(flow(1,1)[0])[1],stats(flow(4,1)[0])[1])
        self.assertGreater(stats(flow(1,5)[0])[1],stats(flow(4,5)[0])[1])
        self.assertLess(stats(flow(1,5)[0])[0],stats(flow(4,5)[0])[0])

    def test_grouping_not_same_as_batch(self):
        changes_group = flow(2,1)[1]
        changes_alternating = flow(2,1,("A","B")*4)[1]
        self.assertEqual((changes_group,changes_alternating),((1,1),(7,7)))

    def test_ledger_and_conservation(self):
        for b in (1,3,4,8):
            rows,_,_=flow(b,1)
            self.assertEqual([r.ident for r in rows],list(range(8)))
            total=stats(rows)[2]
            # Piece-time sum by accumulating a time occupancy count.
            area=sum(sum(r.done_a<=t<r.done_b for r in rows)
                     for t in range(rows[-1].done_b))
            self.assertEqual(area,total)

    def test_empty_not_instant_output(self):
        self.assertEqual(stats(flow(2,1,())[0])[:2],(None,None))


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for delay in (1,5):
            for b in (1,2,4):
                rows,change,moves=flow(b,delay)
                print("batch",b,"transfer",delay,"jobs",len(rows),"changes",change,
                      "moves",moves,"first_last_area_pieces",stats(rows))
    else:
        raise SystemExit("usage: flow.py [--test]")
