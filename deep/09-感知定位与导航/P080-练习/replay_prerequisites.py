"""Replay synthetic evidence envelopes; does not invoke navigation nodes."""
from dataclasses import dataclass
import sys
import unittest


LAYERS = {"asset": (), "startup": ("asset",), "pose": ("startup",),
          "topology": ("pose",), "global_path": ("topology",), "local_freshness": ("global_path",)}


@dataclass(frozen=True)
class Fact:
    identity: str
    layer: str
    map_rev: str
    goal_rev: str
    tick: int
    value: str


def review(records, map_rev, goal_rev, at=10, freshness=3):
    seen = set()
    eligible = {layer: [] for layer in LAYERS}
    excluded = []
    for f in records:
        if not f.identity or f.identity in seen:
            raise ValueError("fact identity missing or reused")
        seen.add(f.identity)
        if f.layer not in LAYERS or f.value not in {"support", "contradiction", "unknown"} or f.tick < 0:
            raise ValueError("malformed fact")
        if (f.map_rev, f.goal_rev) != (map_rev, goal_rev):
            excluded.append((f.identity, "revision_mismatch"))
        elif f.tick > at:
            excluded.append((f.identity, "not_yet_observed"))
        elif f.layer == "local_freshness" and at - f.tick > freshness:
            excluded.append((f.identity, "stale"))
        else:
            eligible[f.layer].append(f)
    state, output = {}, []
    for layer, parents in LAYERS.items():
        facts = eligible[layer]
        latest = max((f.tick for f in facts), default=-1)
        latest_facts = [f for f in facts if f.tick == latest]
        source = tuple(sorted(f.identity for f in latest_facts))
        values = {f.value for f in latest_facts}
        if any(state[p] != "support" for p in parents):
            result = "not_reached"
        elif values == {"support"}:
            result = "support"
        elif values == {"contradiction"}:
            result = "contradiction"
        elif len(values) > 1:
            result = "unresolved_conflict"
        else:
            result = "unknown"
        state[layer] = result
        output.append((layer, result, source))
    return tuple(output), tuple(sorted(excluded))


BASE = tuple(Fact(k+"-0", k, "m1", "g1", 8, "support") for k in LAYERS)
DISCONNECTED = Fact("cut-proof", "topology", "m1", "g1", 9, "contradiction")
OLD_MAP = Fact("old-map", "pose", "m0", "g1", 9, "support")


class Test(unittest.TestCase):
    def test_complete_evidence_no_movement(self):
        self.assertEqual(review(BASE, "m1", "g1")[0], (
            ("asset", "support", ("asset-0",)), ("startup", "support", ("startup-0",)),
            ("pose", "support", ("pose-0",)), ("topology", "support", ("topology-0",)),
            ("global_path", "support", ("global_path-0",)), ("local_freshness", "support", ("local_freshness-0",))))

    def test_positive_contradiction_is_not_missing(self):
        r, e = review(BASE + (DISCONNECTED,), "m1", "g1")
        self.assertEqual(r[3:], (("topology", "contradiction", ("cut-proof",)),
                                 ("global_path", "not_reached", ("global_path-0",)),
                                 ("local_freshness", "not_reached", ("local_freshness-0",))))
        self.assertEqual(e, ())

    def test_missing_wrong_revision_and_stale_are_explicit(self):
        wrong = Fact("old-goal", "pose", "m1", "g0", 9, "support")
        cases = tuple(f for f in BASE if f.layer != "pose") + (OLD_MAP, wrong)
        self.assertEqual(review(cases, "m1", "g1", at=12), (
            (("asset", "support", ("asset-0",)), ("startup", "support", ("startup-0",)),
             ("pose", "unknown", ()), ("topology", "not_reached", ("topology-0",)),
             ("global_path", "not_reached", ("global_path-0",)), ("local_freshness", "not_reached", ())),
            (("local_freshness-0", "stale"), ("old-goal", "revision_mismatch"),
             ("old-map", "revision_mismatch"))))

    def test_future_and_conflict_order_independent(self):
        conflict = Fact("alternate", "pose", "m1", "g1", 8, "contradiction")
        future = Fact("later-resolution", "pose", "m1", "g1", 11, "support")
        sample = BASE + (conflict, future)
        a = review(sample, "m1", "g1")
        self.assertEqual(a, review(reversed(sample), "m1", "g1"))
        self.assertEqual(a[0][2], ("pose", "unresolved_conflict", ("alternate", "pose-0")))
        self.assertEqual(a[1], (("later-resolution", "not_yet_observed"),))
        self.assertEqual(review(sample, "m1", "g1", at=11)[0][2],
                         ("pose", "support", ("later-resolution",)))

    def test_never_silent_duplicates(self):
        with self.assertRaises(ValueError):
            review(BASE + BASE[:1], "m1", "g1")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for name, trial in (("support", BASE), ("map-cut", BASE + (DISCONNECTED,)),
                            ("pose-unknown", tuple(f for f in BASE if f.layer != "pose") + (OLD_MAP,))):
            print(name, *review(trial, "m1", "g1"), sep="\n")
    else:
        raise SystemExit("usage: replay_prerequisites.py [--test]")
