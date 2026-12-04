import json
import unittest
from copy import deepcopy
from itertools import permutations
from pathlib import Path

from model import assess, audit


CARDS = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


class Cases(unittest.TestCase):
    def test_fixed(self):
        expected = [
            ["entered", "old", "unlinked", "started", "entered", "absent",
             "usable", "wait_readers", "exited", "reclaimed", "exited"],
            ["entered", "entered", "old", "unlinked", "started", "exited",
             "wait_readers", "usable", "exited", "reclaimed"],
            ["unlinked", "entered", "absent", "started", "wait_readers", "exited", "reclaimed"],
            ["no_window", "entered", "no_old_claim", "old", "exited",
             "no_old_claim", "unlinked", "wrong_stage", "started", "reclaimed"],
            ["entered", "old", "unlinked", "started", "exited",
             "entered", "no_old_claim", "reclaimed", "exited"],
            ["wrong_stage", "unlinked", "wrong_stage", "started", "wrong_stage",
             "reclaimed", "wrong_stage"],
        ]
        for card, outcomes in zip(CARDS, expected, strict=True):
            self.assertEqual([h["outcome"] for h in assess(card)["history"]], outcomes)

    def test_reference_wait_cohort_coordinate_geometry(self):
        events = ("unA", "gpA", "enA", "exA", "enB", "exB")
        names = {"un": "unlink", "gp": "start", "en": "enter", "ex": "exit"}
        checked = 0
        for perm in permutations(events):
            t = perm.index
            if not (t("unA") < t("gpA") and t("enA") < t("exA") and t("enB") < t("exB")):
                continue
            expect = {person for person in "AB" if t("en" + person) < t("gpA") < t("ex" + person)}
            for cut in range(7):
                rows = [[names[e[:2]], e[-1] if e[:2] in ("en", "ex") else None] for e in perm]
                rows.insert(cut, ["reclaim", None])
                got = assess(dict(id="grid", events=rows))["history"][cut]
                if t("gpA") >= cut:
                    answer = "wrong_stage"
                elif any(t("ex" + person) >= cut for person in expect):
                    answer = "wait_readers"
                else:
                    answer = "reclaimed"
                self.assertEqual(got["outcome"], answer)
                checked += 1
        self.assertEqual(checked, 630)

    def test_readers_after_start_do_not_block(self):
        h = assess(CARDS[0])["history"]
        self.assertEqual((h[9]["stage"], h[9]["active"], h[9]["required"]),
                         ("retired", ["B"], []))

    def test_nested_partial_exit_keeps_blocker(self):
        h = assess(CARDS[1])["history"]
        self.assertEqual(h[5]["required"], ["A"])
        self.assertEqual(h[8]["required"], [])

    def test_bad_inputs(self):
        for d in ({"events": [["start", "A"]]}, {"events": [["enter", None]]},
                  {"events": [["free", None]]}, {"events": [["use", ""]]}, {"id": ""}):
            with self.subTest(d=d), self.assertRaises(ValueError):
                assess(CARDS[0] | d)

    def test_duplicate_and_no_mutation(self):
        rows = deepcopy(CARDS)
        with self.assertRaises(ValueError):
            audit(rows + [rows[0]])
        self.assertEqual(audit(rows), audit(reversed(rows)))
        self.assertEqual(rows, CARDS)


if __name__ == "__main__":
    unittest.main()
