"""Synthetic fixed/dynamic/unknown layer replay. No navigation or live data."""
from dataclasses import dataclass, replace
import sys
import unittest

MAP, FRAME = "training-map-A", "training-frame-A"
WALL, CART, PREDICTED = (0, 0), (1, 0), (2, 0)
FIXED = frozenset({WALL})
CELLS = FIXED | {CART, PREDICTED}
TTL = 2


@dataclass(frozen=True)
class Reading:
    tick: int
    cell: tuple[int, int]
    kind: str
    source: str
    map_id: str = MAP
    frame_id: str = FRAME
    direct: bool = True


@dataclass(frozen=True)
class Book:
    accepted: tuple[Reading, ...] = ()
    journal: tuple[tuple[str, Reading], ...] = ()


def apply(book, reading):
    prior = next((r for r in reversed(book.accepted) if r.cell == reading.cell), None)
    if reading.map_id != MAP or reading.frame_id != FRAME:
        status = "ignored-version-or-frame"
    elif reading.cell not in CELLS or reading.tick < 0 or not reading.source:
        status = "ignored-invalid-evidence"
    elif reading.cell in FIXED:
        status = "ignored-static-map-is-frozen"
    elif not reading.direct or reading.kind not in {"occupied", "clear"}:
        status = "ignored-not-a-direct-observation"
    elif prior is not None and prior.tick >= reading.tick:
        status = "ignored-same-or-older-time"
    else:
        status = "retained-direct-observation"
    replay = book.accepted + (reading,) if status == "retained-direct-observation" else book.accepted
    return Book(replay, book.journal+((status, reading),))


def snapshot(book, tick):
    if tick < 0:
        raise ValueError("negative toy time")
    current = {}
    for cell in sorted(CELLS):
        if cell in FIXED:
            current[cell] = ("fixed", None)
            continue
        latest = next((r for r in reversed(book.accepted) if r.cell == cell and r.tick <= tick), None)
        if latest is None or tick-latest.tick > TTL:
            current[cell] = ("unknown", latest)
        else:
            current[cell] = (latest.kind, latest)
    tentative = {PREDICTED} if current[CART][0] == "occupied" and tick-current[CART][1].tick <= 1 else set()
    return current, frozenset(tentative)


OCC = Reading(0, CART, "occupied", "paper-cart-A")
MISS = Reading(1, CART, "clear", "paper-no-observation", direct=False)
OLD = Reading(4, CART, "clear", "paper-old-map", map_id="training-map-old")
CLEAR = Reading(5, CART, "clear", "paper-clear-ray")


class Test(unittest.TestCase):
    def test_expiry_not_automatic_clear_and_prediction_not_observation(self):
        book = apply(apply(Book(), OCC), MISS)
        self.assertEqual(snapshot(book, 1)[0][CART], ("occupied", OCC))
        self.assertEqual(snapshot(book, 1)[0][PREDICTED], ("unknown", None))
        self.assertEqual(snapshot(book, 1)[1], {PREDICTED})
        self.assertEqual(snapshot(book, 3)[0][CART], ("unknown", OCC))
        self.assertEqual(snapshot(book, 3)[1], frozenset())

    def test_stale_map_and_non_direct_clear_cannot_clear(self):
        book = apply(apply(apply(Book(), OCC), MISS), OLD)
        self.assertEqual([label for label, _ in book.journal],
                         ["retained-direct-observation", "ignored-not-a-direct-observation", "ignored-version-or-frame"])
        self.assertEqual(snapshot(book, 4)[0][CART], ("unknown", OCC))

    def test_independent_clear_with_source_keeps_old_log_and_static(self):
        book = apply(apply(Book(), OCC), CLEAR)
        self.assertEqual(snapshot(book, 5)[0][CART], ("clear", CLEAR))
        self.assertEqual(snapshot(book, 1)[0][CART], ("occupied", OCC))
        changed = apply(book, replace(CLEAR, cell=WALL))
        self.assertEqual(snapshot(changed, 5)[0][WALL], ("fixed", None))
        self.assertEqual(changed.accepted, (OCC, CLEAR))

    def test_same_or_older_source_not_selected(self):
        good = apply(apply(Book(), OCC), CLEAR)
        late = apply(good, replace(CLEAR, tick=4, kind="occupied"))
        same = apply(good, replace(CLEAR, tick=5, kind="occupied"))
        self.assertEqual(late.accepted, good.accepted)
        self.assertEqual(same.journal[-1][0], "ignored-same-or-older-time")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        model = Book()
        for reading in (OCC, MISS, OLD, CLEAR):
            model = apply(model, reading)
        for t in (0, 1, 3, 4, 5):
            cells, forecast = snapshot(model, t)
            print(t, "wall", cells[WALL][0], "cart", cells[CART], "forecast-only", forecast)
        print("journal", [name for name, _ in model.journal])
