"""Pure synthetic evidence taxonomy; no mapping or localization updates."""
from dataclasses import dataclass, replace
import sys
import unittest

FROZEN_MAP = (("west-anchor", 0), ("east-anchor", 8))
VERSION = "teaching-map-A"


@dataclass(frozen=True)
class View:
    time: int
    map_version: str
    epoch: int
    offset: int
    anchors: tuple[int, int]
    foreground: int | None
    static_candidate: int | None


def row(t, fg=None, wall=None, epoch=0, offset=0):
    return View(t, VERSION, epoch, offset, (offset, 8+offset), fg, wall)


CASES = {
    "cart": (row(1, 2), row(2, 4), row(3, 6)),
    "wall": (row(1, wall=4), row(2, wall=4), row(3, wall=4)),
    "reset": (row(1), row(2, epoch=1, offset=12), row(3, epoch=1, offset=12)),
}


def analyze(rows):
    if len(rows) != 3 or any(b.time <= a.time for a, b in zip(rows, rows[1:])):
        return "timing-inadequate", ()
    if any(r.map_version != VERSION for r in rows):
        return "map-version-mismatch", ()
    if any(tuple(a-r.offset for a in r.anchors) != tuple(value for _, value in FROZEN_MAP) for r in rows):
        return "anchor-evidence-conflict", ()
    flags = []
    motion = tuple(r.foreground-r.offset for r in rows if r.foreground is not None)
    if len(motion) == 3 and len(set(motion)) >= 2:
        flags.append("moving-foreground")
    stationary = tuple(r.static_candidate-r.offset for r in rows if r.static_candidate is not None)
    if len(stationary) == 3 and len(set(stationary)) == 1 and stationary[0] not in dict(FROZEN_MAP).values():
        flags.append("persistent-map-change-candidate")
    changes = [(b.epoch-a.epoch, b.offset-a.offset) for a, b in zip(rows, rows[1:])]
    if any(epoch_jump < 0 or (offset_jump and not epoch_jump) for epoch_jump, offset_jump in changes):
        return "reset-metadata-conflict", tuple(flags)
    if any(epoch_jump > 0 for epoch_jump, _ in changes):
        flags.append("localization-epoch-reset")
    if not flags:
        return "insufficient-evidence", ()
    return ("mixed-signals" if len(flags) > 1 else "one-signal"), tuple(flags)


class Test(unittest.TestCase):
    def test_manual_cases_and_unchanged_reference(self):
        self.assertEqual([analyze(x) for x in CASES.values()], [
            ("one-signal", ("moving-foreground",)),
            ("one-signal", ("persistent-map-change-candidate",)),
            ("one-signal", ("localization-epoch-reset",)),
        ])
        self.assertEqual(FROZEN_MAP, (("west-anchor", 0), ("east-anchor", 8)))

    def test_missing_one_persistent_observation_not_clear(self):
        self.assertEqual(analyze((row(1, wall=4), row(2), row(3, wall=4))),
                         ("insufficient-evidence", ()))

    def test_anchor_shift_epoch_and_map_mismatch(self):
        rows = CASES["reset"]
        self.assertEqual(analyze(rows[:1] + (replace(rows[1], anchors=(13, 20)),) + rows[2:]),
                         ("anchor-evidence-conflict", ()))
        self.assertEqual(analyze(rows[:1] + (replace(rows[1], epoch=0),) + rows[2:]),
                         ("reset-metadata-conflict", ()))
        self.assertEqual(analyze(rows[:1] + (replace(rows[1], map_version="another-version"),) + rows[2:]),
                         ("map-version-mismatch", ()))

    def test_coexistence_without_forcing_one_root_cause(self):
        rows = (row(1, 2), row(2, 16, epoch=1, offset=12), row(3, 18, epoch=1, offset=12))
        self.assertEqual(analyze(rows), ("mixed-signals", ("moving-foreground", "localization-epoch-reset")))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for name, logs in CASES.items():
            print(name, analyze(logs))
        print("unchanged frozen reference:", FROZEN_MAP)
