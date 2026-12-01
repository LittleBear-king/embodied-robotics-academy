"""In-memory teaching table, no network, live I/O, or hardware."""
from dataclasses import dataclass
import sys
import unittest


@dataclass(frozen=True)
class Frame:
    session: str
    seq: int


def generated_fixture(missing=(), repeat=(), old=(), reorder=()):
    for t in range(12):
        frames = [] if t in missing else [Frame("current", t)]
        if t in repeat and t:
            frames.append(Frame("current", t - 1))
        if t in old:
            frames.append(Frame("prior", t))
        if t in reorder and t:
            frames.insert(0, Frame("current", t - 1))
        yield tuple(frames)


def replay(slots):
    last_seq = None
    last_receipt = None
    state = "awaiting"
    confirm_tick = None
    results = []
    for t, records in enumerate(slots):
        if last_receipt is not None and t - last_receipt >= 3:
            state = "timed_out"
            confirm_tick = None
        state_on_entry = state
        actions = []
        fresh = False
        for frame in records:
            if frame.session != "current":
                actions.append("old session")
            elif last_seq is not None and frame.seq <= last_seq:
                actions.append("duplicate or older")
            elif frame.seq != t:
                actions.append("wrong fixture slot")
            else:
                last_seq, last_receipt = frame.seq, t
                fresh = True
                actions.append("fresh")
        # No more than one vote per virtual slot; old rows never refresh receipt time.
        if fresh and state in ("awaiting", "timed_out", "confirming"):
            if confirm_tick == t - 1:
                state, confirm_tick = "ready", None
            else:
                state, confirm_tick = "confirming", t
        results.append((t, tuple(actions), state_on_entry, state))
    return tuple(results)


EXAMPLES = {
    "intact": {},
    "single": {"missing": (4,)},
    "intermittent": {"missing": (4, 6, 8), "repeat": (5,)},
    "sustained": {"missing": (4, 5, 6, 7), "repeat": (5, 6), "old": (7,)},
}


class Checks(unittest.TestCase):
    def case(self, name):
        return replay(generated_fixture(**EXAMPLES[name]))

    def test_baseline_matches_gate(self):
        self.assertEqual([r[3] for r in self.case("intact")[:4]],
                         ["confirming", "ready", "ready", "ready"])

    def test_single_and_intermittent_not_timeout(self):
        for name in ("single", "intermittent"):
            result = self.case(name)
            self.assertEqual(len(result), 12)
            self.assertTrue(all(r[2:] == ("ready", "ready") for r in result[2:]))
        self.assertEqual(self.case("intermittent")[5][1], ("fresh", "duplicate or older"))

    def test_equal_missing_counts_different_outcomes(self):
        scattered = replay(generated_fixture(missing=(3, 5, 7, 9)))
        sustained = self.case("sustained")
        for trace in (scattered, sustained):
            self.assertEqual(sum("fresh" in r[1] for r in trace), 8)
        self.assertTrue(all(r[2:] == ("ready", "ready") for r in scattered[2:]))
        self.assertEqual(sustained[6][3], "timed_out")

    def test_stale_rows_do_not_rescue(self):
        result = self.case("sustained")
        self.assertEqual(result[6], (6, ("wrong fixture slot",), "timed_out", "timed_out"))
        self.assertEqual(result[7], (7, ("old session",), "timed_out", "timed_out"))

    def test_reconfirm_two_distinct_ticks(self):
        result = self.case("sustained")
        self.assertEqual(result[8][2:], ("timed_out", "confirming"))
        self.assertEqual(result[9][2:], ("confirming", "ready"))
        missed = replay(generated_fixture(missing=(4, 5, 6, 7, 9), repeat=(8, 9)))
        self.assertEqual(missed[8][3], "confirming")
        self.assertEqual(missed[10][3], "confirming")
        self.assertEqual(missed[11][3], "ready")

    def test_inclusive_timeout_boundary_with_arrival(self):
        result = replay(generated_fixture(missing=(4, 5)))
        self.assertEqual(result[5][3], "ready")
        self.assertEqual(result[6][2:], ("timed_out", "confirming"))

    def test_same_slot_copy_and_reset(self):
        original = tuple(generated_fixture())
        double = list(original)
        double[0] += double[0]
        self.assertEqual(replay(double)[0][1:], (("fresh", "duplicate or older"), "awaiting", "confirming"))
        self.assertEqual(replay(original), self.case("intact"))

    def test_duplicate_order_changes_reason_not_freshness(self):
        before = replay(generated_fixture(missing=(4,), reorder=(5,)))[5]
        after = replay(generated_fixture(missing=(4,), repeat=(5,)))[5]
        self.assertEqual(before[1], ("wrong fixture slot", "fresh"))
        self.assertEqual(after[1], ("fresh", "duplicate or older"))
        self.assertEqual(before[2:], after[2:])

    def test_exact_shown_fresh_counts(self):
        fresh_counts = [sum("fresh" in actions for _, actions, _, _ in self.case(k)) for k in EXAMPLES]
        self.assertEqual(fresh_counts, [12, 11, 9, 8])


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv) == 1:
        for k, cfg in EXAMPLES.items():
            print(k)
            for row in replay(generated_fixture(**cfg)):
                print(" ", row)
    else:
        sys.exit("use --test or no argument")
