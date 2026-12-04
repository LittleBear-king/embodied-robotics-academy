"""Pure arithmetic event model. Does not import or run any RL package."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
import sys
import unittest


def vector_events(interval, lanes, count):
    stride = max(interval // lanes, 1)
    return tuple(i * lanes for i in range(1, count + 1) if i % stride == 0)


def counted_events(interval, lanes, count):
    return tuple(i * lanes for i in range(1, count + 1)
                 if (i - 1) * lanes // interval < i * lanes // interval)


def reference_events(interval, lanes, count):
    stride = max(interval // lanes, 1)
    threshold_positions = (j * stride for j in range(1, count // stride + 1))
    piece_sizes = (lanes,) * count
    return tuple(sum(piece_sizes[:p]) for p in threshold_positions)


def replay(period, tau, events, state=(0, F(0), F(0), -1, 0, 0)):
    # Success count, online, target, running-stat version, target epoch, reads.
    k, online, target, stat, epoch, reads = state
    out = []
    for op, x in events:
        if op == "read":
            reads += 1
            out.append((reads, epoch, target, stat))
        elif op == "write":
            k += 1
            online = F(x)
            if k % period == 0:
                target = (1 - tau) * target + tau * online
                epoch += 1
                stat = k
        elif op != "skip":
            raise ValueError("unknown event")
    return (k, online, target, stat, epoch, reads), tuple(out)


def prefix_reference(period, tau, events):
    out = []
    for i, (op, _) in enumerate(events):
        if op != "read":
            continue
        writes = [v for event, v in events[:i] if event == "write"]
        sources = writes[period - 1::period]
        m = len(sources)
        target = sum((tau * (1 - tau) ** (m - j - 1) * v
                      for j, v in enumerate(sources)), F(0))
        out.append((len(out) + 1, m, target, m * period if m else -1))
    return tuple(out)


def snapshot(weights, auxiliary, clock):
    doc = {"version": 1, "weights": list(weights), "auxiliary": auxiliary, "clock": clock}
    raw = json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()
    return raw, sha256(raw).hexdigest()


def check_snapshot(blob, digest):
    if sha256(blob).hexdigest() != digest:
        raise ValueError("digest mismatch")
    data = json.loads(blob)
    if (type(data) is not dict or set(data) != {"version", "weights", "auxiliary", "clock"}
            or type(data["version"]) is not int or data["version"] != 1
            or type(data["clock"]) is not int
            or data["clock"] < 0 or type(data["auxiliary"]) is not int
            or type(data["weights"]) is not list or len(data["weights"]) != 2
            or any(type(x) is not int for x in data["weights"])):
        raise ValueError("schema mismatch")
    return data


SEQUENCE = (("read", 0), ("write", 2), ("skip", 99), ("read", 0), ("write", 6),
            ("read", 0), ("write", 10), ("read", 0), ("write", 14), ("read", 0))


def report():
    state, reads = replay(2, F(1, 2), SEQUENCE)
    resume_state, _ = replay(2, F(1, 2), SEQUENCE[:4])
    _, broken = replay(2, F(1, 2), SEQUENCE[4:], (0,) + resume_state[1:])
    return dict(vector=vector_events(5, 2, 8), crossing=counted_events(5, 2, 8),
                full_reads=[str(x[2]) for x in reads],
                bad_resume_values=[str(x[2]) for x in broken], end_count=state[0],
                end_target=str(state[2]), end_stat=state[3], end_epoch=state[4],
                clock_cases=7 * 6 * 11, split_checks=4 * 3 * (len(SEQUENCE) + 1))


class Tests(unittest.TestCase):
    def test_clock(self):
        for c, lanes, n in product(range(1, 8), range(1, 7), range(11)):
            self.assertEqual(vector_events(c, lanes, n), reference_events(c, lanes, n))
        self.assertEqual(vector_events(5, 2, 8), (4, 8, 12, 16))
        self.assertEqual(counted_events(5, 2, 8), (6, 10, 16))

    def test_resume_exact_at_every_cut(self):
        for c, tau, cut in product(range(1, 5), (F(0), F(1, 2), F(1)),
                                   range(len(SEQUENCE) + 1)):
            expected, all_reads = replay(c, tau, SEQUENCE)
            self.assertEqual(all_reads, prefix_reference(c, tau, SEQUENCE))
            saved, first = replay(c, tau, SEQUENCE[:cut])
            final, second = replay(c, tau, SEQUENCE[cut:], saved)
            self.assertEqual((final, first + second), (expected, all_reads))

    def test_schedule(self):
        self.assertEqual(report()["full_reads"], ["0", "0", "3", "3", "17/2"])
        self.assertEqual(report()["bad_resume_values"], ["0", "5", "5"])
        _, read = replay(2, F(1, 2), SEQUENCE)
        self.assertEqual(tuple((x[1], x[3]) for x in read), ((0, -1), (0, -1), (1, 2), (1, 2), (2, 4)))

    def test_duplicate_soft_publish(self):
        _, read = replay(2, F(1, 2), SEQUENCE)
        v = read[2][2]
        self.assertEqual(v, 3)
        self.assertEqual((v + 6) / 2, F(9, 2))

    def test_bundle(self):
        raw, digest = snapshot((1, -2), 4, 8)
        self.assertEqual(check_snapshot(raw, digest)["weights"], [1, -2])
        with self.assertRaises(ValueError):
            check_snapshot(raw[:-1], digest)
        with self.assertRaises(ValueError):
            check_snapshot(*snapshot((1,), 4, 8))
        with self.assertRaises(ValueError):
            check_snapshot(*snapshot((1, -2), 4, -1))

    def test_action_probe(self):
        raw, digest = snapshot((1, -2), 4, 8)
        original = check_snapshot(raw, digest)
        other = check_snapshot(*snapshot((-2, 1), 4, 8))
        self.assertEqual(sum(original["weights"]), sum(other["weights"]))
        x = (2, -1)
        self.assertEqual(sum(a * b for a, b in zip(x, original["weights"])), 4)
        self.assertEqual(sum(a * b for a, b in zip(x, other["weights"])), -5)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
