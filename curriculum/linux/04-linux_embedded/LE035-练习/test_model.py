from itertools import permutations
import json
from pathlib import Path
import unittest

from model import replay

CASES = {row["name"]: row["events"] for row in json.loads(
    Path(__file__).with_name("cases.json").read_text(encoding="utf8"))}


class Lifecycle(unittest.TestCase):
    def test_defer_new_attempt_then_close(self):
        result, at, state = replay(CASES["defer-then-pass"])
        self.assertEqual((result, at, state.attempts, state.attachments), ("complete", None, 2, 1))
        self.assertEqual((state.phase, state.prepared, state.work, state.observer),
                         ("released", False, False, False))
        self.assertEqual(replay(CASES["defer-with-debt"])[:2], ("invalid", 3))

    def test_business_and_object_invariants(self):
        result, at, state = replay(CASES["unregistered-still-held"])
        self.assertEqual((result, at, state.phase, state.observer),
                         ("prefix", None, "unregistered", True))
        for name, at in (("premature-remove", 6), ("premature-release", 9),
                         ("new-work-after-close", 5)):
            with self.subTest(name=name):
                self.assertEqual(replay(CASES[name])[:2], ("invalid", at))

    def test_cancel_and_failure_never_bound(self):
        for name in ("cancel-waiting", "probe-failure"):
            result, _, s = replay(CASES[name])
            self.assertEqual((result, s.attempts, s.attachments), ("complete", 1, 0))
        self.assertEqual(replay("PDUXR")[:2], ("invalid", 3))

    def test_rebind_or_release_observer_first(self):
        self.assertEqual(replay(CASES["rebind-without-unregister"])[2].attachments, 2)
        self.assertEqual(replay(CASES["early-observer-finished"])[0], "complete")

    def test_malformed_and_after_terminal(self):
        self.assertEqual(replay("")[:2], ("prefix", None))
        self.assertEqual(replay("?")[:2], ("invalid", 1))
        self.assertEqual(replay("UXRT")[:2], ("invalid", 4))

    def test_independent_position_enumeration(self):
        edges = ("CT", "TB", "TQ", "BM", "QM", "MU", "UR", "XR")
        worlds = accepted = 0
        for seq in permutations("CTBQMUXR"):
            pos = dict(zip(seq, range(8)))
            desired = all(pos[a] < pos[b] for a, b in edges)
            got = replay("PS" + "".join(seq))[0] == "complete"
            self.assertEqual(got, desired)
            worlds += 1
            accepted += got
        self.assertEqual((worlds, accepted), (40320, 14))


if __name__ == "__main__":
    unittest.main()
