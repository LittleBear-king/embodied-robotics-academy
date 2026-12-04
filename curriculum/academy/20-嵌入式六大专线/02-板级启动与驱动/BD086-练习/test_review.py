from dataclasses import replace
from itertools import product
import unittest
from review_model import Row, review

def row(signal="A", phase="work", controller="stone", pin=0, net="n", mode="observe"):
    return Row(signal, phase, controller, pin, net, "read", mode, "owner")

class Review(unittest.TestCase):
    def test_named_example(self):
        a = row("status")
        b = row("quality")
        c = replace(row("feedback", pin=1, net="lamp", mode="exclusive"), function="indicate")
        d = row("status", phase="sleep", mode="exclusive")
        old = (a, b, c, d)
        new = (d, replace(b, net="diagnostic"), replace(c, controller="cedar"),
               a, row("transfer", controller="cedar", net="handoff"))
        self.assertEqual(review(old, old), ((), (), (), ()))
        self.assertEqual(review(old, new), (
            (("transfer","work"),), (),
            ((("feedback","work"),("controller",)), (("quality","work"),("net",))),
            ((("quality","work"),("status","work")),)))
        self.assertEqual(review(old, tuple(reversed(new))), review(old, new))

    def test_exhaustive_pair_oracle(self):
        options = list(product(("work","sleep"), ("stone","cedar"), (0,1), ("n","m"),
                               ("observe","exclusive")))
        checked = hits = 0
        # Independent oracle: equality-class witness patterns,
        # derived here by explicit full-pattern membership rather than buckets.
        incompatible = {("observe","exclusive"), ("exclusive","observe"),
                        ("exclusive","exclusive")}
        for l, r in product(options, repeat=2):
            shares_net = l[3] == r[3]
            alternatives = [
                (*l[:3], l[3], modes) for modes in incompatible
            ] + [
                (*l[:3], ("m" if l[3] == "n" else "n"), modes)
                for modes in incompatible | {("observe","observe")}
            ]
            descriptor = (*r[:4], (l[4], r[4]))
            wanted = descriptor in alternatives
            got = review((), (row("A", *l), row("B", *r)))
            self.assertEqual(bool(got[3]), wanted)
            self.assertEqual(len(got[0]), 2)
            if wanted:
                self.assertEqual(got[3], ((("A",l[0]),("B",r[0])),))
                hits += 1
            if l == r and shares_net and l[4] == "observe":
                self.assertFalse(wanted)
            checked += 1
        self.assertEqual((checked, hits), (1024, 112))

    def test_changes_separate_from_conflicts(self):
        r = row()
        for name, value in (("controller","cedar"),("pin",1),("net","m"),
                            ("function","new"),("mode","exclusive"),("owner","two")):
            self.assertEqual(review((r,), (replace(r, **{name:value}),))[2],
                             ((("A","work"),(name,)),))
        self.assertEqual(review((r,), (row(phase="sleep"),))[:2],
                         ((("A","sleep"),),(("A","work"),)))
        old = (row("A",mode="exclusive"), row("B"), row("C"))
        self.assertEqual(review(old, old)[3], (
            (("A","work"),("B","work")), (("A","work"),("C","work"))))
        self.assertEqual(review(old, old)[:3], ((),(),()))

    def test_invalid(self):
        r = row()
        for bad in ([r], (r,r), (replace(r, pin=True),), (replace(r, phase="transition"),),
                    (replace(r, owner=""),), (replace(r, controller="ghost"),)):
            with self.assertRaises(ValueError):
                review((), bad)

if __name__ == "__main__":
    unittest.main()
