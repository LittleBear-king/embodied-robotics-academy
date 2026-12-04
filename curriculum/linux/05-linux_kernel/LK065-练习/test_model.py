import json
import unittest
from copy import deepcopy
from itertools import product
from pathlib import Path

from model import assess, audit


CARDS = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


class Cases(unittest.TestCase):
    def test_fixed(self):
        expected = [
            (["got", "unpublished", "closed", "not_ready", "used", "returned", "finalized"], 0),
            (["no_ticket", "no_ticket", "unpublished", "finalized"], 0),
            (["got", "foreign", "used", "unpublished", "returned", "foreign", "finalized"], 0),
            (["got", "known_ticket", "returned", "no_ticket", "known_ticket", "got"], 2),
            (["got", "got", "unpublished", "returned", "not_ready", "returned"], 0),
            (["not_ready", "unpublished", "closed", "finalized", "already_final", "closed", "no_ticket"], 0),
        ]
        for card, (events, count) in zip(CARDS, expected, strict=True):
            out = assess(card)
            self.assertEqual([e["outcome"] for e in out["history"]], events)
            self.assertEqual(out["count"], count)

    def test_one_ticket_reference_from_indices(self):
        checked = 0
        verbs = ("get", "put", "use", "close", "settle")
        for seq in product(verbs, repeat=6):
            events = [[v, 2, "A" if v in ("get", "put", "use") else None] for v in seq]
            out = assess(dict(id="grid", generation=2, events=events))
            closed = seq.index("close") if "close" in seq else len(seq)
            granted = seq[:closed].index("get") if "get" in seq[:closed] else len(seq)
            returned = next((i for i, v in enumerate(seq) if i > granted and v == "put"), len(seq))
            clears = max(closed, returned if granted < len(seq) else closed)
            finalized = next((i for i, v in enumerate(seq) if i > clears and v == "settle"), len(seq))
            for i, entry in enumerate(out["history"]):
                self.assertEqual(entry["count"], int(i < closed) + int(granted <= i < returned))
                expected = "open" if i < closed else "finalized" if i >= finalized else "draining"
                self.assertEqual(entry["stage"], expected)
                if seq[i] == "use":
                    self.assertEqual(entry["outcome"], "used" if granted < i < returned else "no_ticket")
            checked += 1
        self.assertEqual(checked, 15625)

    def test_zero_is_not_finalized(self):
        out = assess(CARDS[4])
        self.assertEqual((out["count"], out["stage"]), (0, "draining"))
        self.assertEqual(assess(CARDS[4] | {"events": CARDS[4]["events"] +
                         [["settle", 2, None]]})["stage"], "finalized")

    def test_wrong_generation_no_state_change(self):
        a = assess(CARDS[2])
        self.assertEqual(a["history"][1]["count"], a["history"][0]["count"])
        self.assertEqual(a["history"][5]["stage"], a["history"][4]["stage"])

    def test_malformed(self):
        for d in ({"generation": True}, {"events": [["close", 2, "A"]]},
                  {"events": [["get", 2, None]]}, {"events": [["off", 2, None]]},
                  {"events": [["get", False, "A"]]}, {"id": ""}):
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
