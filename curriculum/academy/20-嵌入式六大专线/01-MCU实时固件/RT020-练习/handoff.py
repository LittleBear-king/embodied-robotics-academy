"""Finite synthetic interrupt-to-thread ledger; no I/O besides test output."""
from collections import Counter, deque
from itertools import product
import unittest


def replay(bursts, service, capacity, ttl):
    """Integer ticks. Service precedes arrivals; stop without auto-drain."""
    if capacity < 1 or ttl < 0 or len(bursts) != len(service):
        raise ValueError("contract")
    q, ledger = deque(), []
    ids = set()
    for t, (arrivals, ready) in enumerate(zip(bursts, service)):
        if ready and q:
            name, born = q.popleft()
            ledger.append((t, name, "expired" if t - born > ttl else "used"))
        for name in arrivals:
            if name in ids:
                raise ValueError("duplicate")
            ids.add(name)
            if len(q) == capacity:
                ledger.append((t, name, "full"))
            else:
                q.append((name, t))
                ledger.append((t, name, "queued"))
    return ledger, tuple(name for name, _ in q)


def witnesses(bursts, ledger, pending):
    """Independent conservation audit. It does not prove FIFO, TTL or liveness."""
    born = {name: t for t, group in enumerate(bursts) for name in group}
    paths = {name: [] for name in born}
    defects = []
    for t, name, phase in ledger:
        if name not in paths:
            defects.append(("foreign", name))
            continue
        paths[name].append((t, phase))
    repeated = Counter(pending)
    for name in repeated.keys() - paths.keys():
        defects.append(("foreign-pending", name))
    for name, p in paths.items():
        kinds = tuple(phase for _, phase in p)
        if repeated[name] == 1:
            valid = kinds == ("queued",)
        elif repeated[name] == 0:
            valid = kinds in (("full",), ("queued", "used"), ("queued", "expired"))
        else:
            valid = False
        if not valid or p[0][0] != born[name] or p[-1][0] < p[0][0]:
            defects.append(("path", name))
    return sorted(defects)


class Lab(unittest.TestCase):
    def test_two_bursts(self):
        bursts = [("a", "b", "c"), ("d", "e"), (), (), (), ()]
        ledger, pending = replay(bursts, [0, 1, 0, 1, 1, 0], 2, 2)
        expected = [
            (0, "a", "queued"), (0, "b", "queued"), (0, "c", "full"),
            (1, "a", "used"), (1, "d", "queued"), (1, "e", "full"),
            (3, "b", "expired"), (4, "d", "expired"),
        ]
        self.assertEqual((ledger, pending), (expected, ()))
        self.assertEqual(witnesses(bursts, ledger, pending), [])
        self.assertEqual(witnesses(bursts, [r for r in ledger if r[1] != "e"], pending),
                         [("path", "e")])
        self.assertEqual(witnesses(bursts, ledger + [(4, "a", "used")], pending),
                         [("path", "a")])
        false_ledger = [r if r[1] != "b" or r[0] == 0 else (3, "b", "used") for r in ledger]
        self.assertFalse(witnesses(bursts, false_ledger, pending))
        self.assertNotEqual(false_ledger, expected)

    def test_cut_and_equal(self):
        bursts = [("a", "b"), ()]
        ledger, pending = replay(bursts, [1, 1], 2, 1)
        self.assertEqual(ledger, [(0, "a", "queued"), (0, "b", "queued"), (1, "a", "used")])
        self.assertEqual(pending, ("b",))
        self.assertEqual(witnesses(bursts, ledger, pending), [])
        self.assertEqual(witnesses(bursts, ledger, ()), [("path", "b")])
        self.assertEqual(witnesses(bursts, ledger, ("b", "b")), [("path", "b")])
        self.assertEqual(witnesses(bursts, ledger, ("b", "ghost")), [("foreign-pending", "ghost")])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            replay([("a", "a")], [0], 2, 2)

    def test_independent_slots(self):
        runs = 0
        for counts in product(range(3), repeat=4):
            bursts = [tuple((t, i) for i in range(n)) for t, n in enumerate(counts)]
            for ready in product(range(2), repeat=4):
                for cap, ttl in product((1, 2), (0, 1, 2)):
                    ledger, pending = replay(bursts, ready, cap, ttl)
                    self.assertFalse(witnesses(bursts, ledger, pending))
                    # Derive all slot assignments by earliest eligible opportunity.
                    # For each admission simulate its reserved departure, not a deque.
                    assigned, expected = {}, []
                    for t, group in enumerate(bursts):
                        for name in group:
                            occupants = sum(exit_t > t for exit_t in assigned.values())
                            if occupants >= cap:
                                expected.append((t, name, "full"))
                                continue
                            unobtainable = set(assigned.values())
                            exit_t = next((s for s in range(t + 1, 4)
                                           if ready[s] and s not in unobtainable), 4)
                            assigned[name] = exit_t
                            expected.append((t, name, "queued"))
                    for name, exit_t in assigned.items():
                        if exit_t < 4:
                            expected.append((exit_t, name,
                                             "used" if exit_t <= name[0] + ttl else "expired"))
                    self.assertEqual(sorted(ledger), sorted(expected))
                    self.assertEqual(pending, tuple(k for k, v in assigned.items() if v == 4))
                    runs += 1
        self.assertEqual(runs, 7776)


if __name__ == "__main__":
    unittest.main()
