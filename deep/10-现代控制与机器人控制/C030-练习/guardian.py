"""Small exact, offline hybrid automaton; no devices or external input."""
from dataclasses import dataclass
from fractions import Fraction as Q
import unittest

D = Q(2)
B = Q(1, 2)


@dataclass(frozen=True)
class State:
    mode: str
    x: Q
    age: Q


def invariant(s):
    if s.mode == "TRACK":
        return abs(s.x) <= 1 and 0 <= s.age <= D
    if s.mode == "HOLD":
        return abs(s.x) <= B and s.age == 0
    return False


def flow(s, h):
    if not invariant(s) or h < 0:
        raise ValueError("invalid initial state or elapsed time")
    if s.mode == "HOLD":
        return s
    if h > D - s.age:
        raise ValueError("flow would cross mandatory deadline")
    x = (1 if s.x >= 0 else -1) * max(Q(0), abs(s.x) - h / 8)
    return State("TRACK", x, s.age + h)


def choose(s, packet):
    if not invariant(s) or not set(packet) <= {"trip", "ack", "release"}:
        raise ValueError("invalid guard input")
    if s.mode == "TRACK":
        if "trip" in packet:
            return "trip"
        if s.age == D:
            return "timeout"
        if "ack" in packet:
            return "ack"
    elif "trip" in packet:
        return "latch"
    elif "release" in packet:
        return "release"
    return None


def reset(s, edge):
    if edge in {"trip", "timeout"}:
        return State("HOLD", s.x / 2, Q(0))
    if edge == "release":
        return State("TRACK", s.x, Q(0))
    if edge == "ack":
        return State("TRACK", s.x, Q(0))
    if edge in {"latch", None}:
        return s
    raise ValueError("unknown edge")


def replay(initial, events, end):
    """Batch exact simultaneous external events; fire internally timed deadlines."""
    if not invariant(initial) or end < 0:
        raise ValueError("invalid initial replay bounds")
    by_time = {}
    for t, event in events:
        if not 0 <= t <= end:
            raise ValueError("event outside replay")
        by_time.setdefault(t, set()).add(event)
    by_time.setdefault(end, set())
    log = []
    now, state = Q(0), initial

    def step(at, packet):
        nonlocal now, state
        pre = flow(state, at - now)
        edge = choose(pre, packet)
        post = reset(pre, edge)
        if not invariant(post):
            raise AssertionError((at, edge, pre, post))
        log.append((at, tuple(sorted(packet)), pre, edge, post))
        now, state = at, post

    for t, packet in sorted(by_time.items()):
        if state.mode == "TRACK":
            deadline = now + D - state.age
            if deadline < t:
                step(deadline, set())
        step(t, packet)
    return log


def fixtures():
    s = State("TRACK", Q(1), Q(0))
    return {
        "deadline_tie": replay(s, [(Q(2), "ack")], Q(3)),
        "deadline_between_samples": replay(s, [], Q(3)),
        "trip_release_tie": replay(s, [(Q(1), "trip"), (Q(1), "release"),
                                       (Q(3, 2), "release")], Q(3)),
    }


class TestHybrid(unittest.TestCase):
    def test_deadline_tie_not_ack(self):
        at, packet, pre, edge, post = fixtures()["deadline_tie"][0]
        self.assertEqual((at, packet, edge), (D, ("ack",), "timeout"))
        self.assertEqual((pre.x, post.x, post.age), (Q(3, 4), Q(3, 8), Q(0)))
        self.assertEqual(reset(pre, "ack").mode, "TRACK")

    def test_deadline_not_missed_on_sparse_sampling(self):
        rows = fixtures()["deadline_between_samples"]
        self.assertEqual([(t, edge) for t, _, _, edge, _ in rows],
                         [(D, "timeout"), (Q(3), None)])
        with self.assertRaises(ValueError):
            flow(State("TRACK", Q(1), Q(0)), Q(3))

    def test_mandatory_jump_at_initial_boundary(self):
        s = State("TRACK", Q(-1), D)
        self.assertEqual(replay(s, [], Q(0))[0][-1], State("HOLD", -B, Q(0)))

    def test_trip_over_deadline_and_release(self):
        rows = fixtures()["trip_release_tie"]
        self.assertEqual((rows[0][3], rows[0][-1].x), ("trip", Q(7, 16)))
        self.assertEqual((rows[1][3], rows[1][-1].mode), ("release", "TRACK"))
        self.assertEqual(choose(State("TRACK", Q(0), D), {"trip", "ack"}), "trip")

    def test_hold_latch_and_mode_filters(self):
        s = State("HOLD", B, Q(0))
        self.assertEqual(choose(s, {"trip", "release"}), "latch")
        self.assertIsNone(choose(s, {"ack"}))
        self.assertIsNone(choose(State("TRACK", Q(0), Q(1)), {"release"}))

    def test_reset_failure_can_skip_global_alarm(self):
        pre = State("TRACK", Q(3, 4), D)
        wrong = State("HOLD", pre.x, Q(0))
        self.assertLessEqual(abs(wrong.x), 1)
        self.assertFalse(invariant(wrong))
        self.assertTrue(invariant(reset(pre, "timeout")))

    def test_invariant_grid_and_segment_semigroup(self):
        # Regression witnesses, not a proof over arbitrary continuous state.
        for i in range(-16, 17):
            for j in range(5):
                s = State("TRACK", Q(i, 16), Q(j, 2))
                h = (D - s.age) / 2
                a = flow(s, h)
                self.assertTrue(invariant(a))
                self.assertEqual(flow(a, h), flow(s, 2 * h))
                for packet in (set(), {"trip"}, {"ack"}, {"release"}, {"trip","ack"}):
                    self.assertTrue(invariant(reset(a, choose(a, packet))))


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--demo"]:
        for name, rows in fixtures().items():
            print(name)
            for t, labels, pre, edge, post in rows:
                print(" ", t, labels, pre, edge, post)
    else:
        unittest.main()
