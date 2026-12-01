"""Integer-clock exercise. No threads, timers, devices, I/O or ROS."""
from collections import deque
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Trace:
    samples: tuple
    dropped: tuple
    query: tuple


def play(mode, depth=2, duration=5):
    if mode not in ("inline", "worker") or depth < 1 or duration < 1:
        raise ValueError("invalid lesson scenario")
    pending, samples, dropped, query = deque(), [], [], []
    request_at, last_tick = 3, 11
    blocked = False
    for tick in range(last_tick + 1):
        if tick < 10:
            if len(pending) == depth:
                dropped.append(pending.popleft())
            pending.append(tick)
        if tick == request_at:
            query.append(("start", tick))
        if tick == request_at + duration:
            query.append(("complete", tick))
        blocked = mode == "inline" and request_at <= tick < request_at + duration
        if pending and not blocked:
            arrival = pending.popleft()
            samples.append((arrival, tick, tick - arrival))
    return Trace(tuple(samples), tuple(dropped), tuple(query))


def accept(record, now, epoch, max_age):
    published, session = record
    return session == epoch and 0 <= now - published <= max_age


class Tests(unittest.TestCase):
    def test_inline_exact_trace(self):
        inline = play("inline")
        self.assertEqual(inline.samples, ((0,0,0),(1,1,0),(2,2,0),(7,8,1),(8,9,1),(9,10,1)))
        self.assertEqual(inline.dropped, (3,4,5,6))

    def test_worker_exact_trace(self):
        worker = play("worker")
        self.assertEqual(worker.samples, tuple((i,i,0) for i in range(10)))
        self.assertEqual(worker.dropped, ())
        self.assertEqual(worker.query, play("inline").query)
        self.assertEqual(worker.query, (("start",3),("complete",8)))

    def test_accounting(self):
        for mode in ("inline", "worker"):
            trace = play(mode)
            self.assertEqual(sorted([a for a, _, _ in trace.samples] + list(trace.dropped)), list(range(10)))

    def test_depth_moves_loss_into_delay(self):
        depth = play("inline", 6)
        self.assertEqual(depth.dropped, ())
        self.assertEqual(depth.samples[3], (3,8,5))
        self.assertEqual(depth.samples[-1], (6,11,5))
        self.assertEqual(set(range(10)) - {a for a,_,_ in depth.samples}, {7,8,9})

    def test_drop_does_not_look_like_latency(self):
        inline = play("inline", 1)
        self.assertGreater(len(inline.dropped), len(play("inline", 2).dropped))
        self.assertEqual(max(l for _,_,l in inline.samples), 0)

    def test_expired_and_old_epoch(self):
        self.assertTrue(accept((8,"A"),9,"A",2))
        self.assertFalse(accept((8,"A"),11,"A",2))
        self.assertFalse(accept((8,"A"),9,"B",2))
        self.assertFalse(accept((10,"A"),9,"A",2))

    def test_validation(self):
        for params in (("worker", 0, 5), ("inline", 1, 0), ("undefined", 1, 5)):
            with self.assertRaises(ValueError):
                play(*params)


if __name__ == "__main__":
    unittest.main(verbosity=2)
