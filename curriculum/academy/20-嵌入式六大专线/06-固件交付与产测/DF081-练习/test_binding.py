from dataclasses import replace
from itertools import permutations, product
import unittest

from binding import Plan, Receipt, review

SUBJECT = ("issuer-a", "041", 1)
OTHER = ("issuer-a", "041", 2)
P = Plan(SUBJECT, 3, "params-b", "station-a", ("link", "timing"))
A = Receipt("event-a", SUBJECT, 3, "params-b", "station-a", "link", "pass")
B = Receipt("event-b", SUBJECT, 3, "params-b", "station-a", "timing", "pass")


class BindingTests(unittest.TestCase):
    def test_good_and_alias(self):
        other = replace(B, event="event-c", key=OTHER)
        for rows in permutations((A, B, other, A)):
            self.assertEqual(
                review((P,), rows),
                (((SUBJECT, "reviewable", (("link", "pass"), ("timing", "pass")), ()),),
                 1, ("event-c",)),
            )
        self.assertEqual(review((P,), (A, other))[0][0][1], "incomplete")

    def test_same_names_wrong_binding(self):
        for row in (replace(B, attempt=2), replace(B, params="params-a"),
                    replace(B, station="station-b"), replace(B, check="unapproved")):
            with self.subTest(row=row):
                got = review((P,), (A, row))[0][0]
                self.assertEqual(got[1:],
                                 ("hold", (("link", "pass"), ("timing", "missing")),
                                  ("identity_mismatch",)))

    def test_primary_conflict_and_duplicate_slot(self):
        with self.assertRaises(ValueError):
            review((P,), (A, replace(A, outcome="fail"), B))
        got = review((P,), (A, replace(A, event="another"), replace(B, outcome="fail")))[0][0]
        self.assertEqual(got[1:], ("hold", (("link", "collision"), ("timing", "fail")),
                                   ("slot_collision",)))

    def test_negative_and_source_contract(self):
        for plan, rows in [((P, P), (A,)), ((replace(P, checks=()),), (A,)),
                           ((P,), (replace(A, outcome="approved"),)),
                           ((P,), (replace(B, attempt=True),))]:
            with self.subTest(plan=plan, rows=rows), self.assertRaises(ValueError):
                review(plan, rows)

    def test_independent_states(self):
        count = 0
        rank = {"pass": 0, "missing": 1, "fail": 2, "invalid": 3}
        status = ("reviewable", "incomplete", "negative", "hold")
        for x, y, bad, dup in product(rank, rank, (False, True), (False, True)):
            rows = [replace(r, outcome=o) for r, o in zip((A, B), (x, y)) if o != "missing"]
            if bad:
                rows += [replace(B, event="wrong-station", station="station-b")]
            if dup and rows:
                rows.append(rows[-1])
            actual, duplicates, _ = review((P,), rows)
            self.assertEqual(actual[0][1],
                             status[max(rank[x], rank[y], 3 if bad else 0)])
            self.assertEqual(duplicates, int(dup and bool(rows)))
            count += 1
        self.assertEqual(count, 64)


if __name__ == "__main__":
    unittest.main(verbosity=2)
