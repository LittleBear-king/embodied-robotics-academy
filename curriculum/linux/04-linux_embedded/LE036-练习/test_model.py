from collections import Counter
from itertools import product
import unittest

from model import prepare


class Ledger(unittest.TestCase):
    def test_same_prefix_different_immediate_debt(self):
        a = prepare(("ok","before","ok","ok"), True)
        b = prepare(("ok","enlist","ok","ok"), True)
        self.assertEqual(a["attempted"], list("AB"))
        self.assertEqual(b["attempted"], list("AB"))
        self.assertEqual(a["acquired"], list("A"))
        self.assertEqual(b["acquired"], list("AB"))
        self.assertEqual(a["cleanup"], [("managed","A")])
        self.assertEqual(b["cleanup"], [("reset","B"),("managed","A")])

    def test_unreached_outer_slot_ignored(self):
        sample = ("ok","ok","enlist","before")
        a = prepare(sample, True)
        self.assertEqual(a, prepare(sample, False))
        self.assertEqual(a["cleanup"], [("reset","C"),("managed","B"),("managed","A")])
        self.assertEqual(a["attempted"], list("ABC"))

    def test_equal_order_different_owner(self):
        first = prepare(("ok","ok","ok","enlist"), True)
        second = prepare(("ok",)*4, False)
        self.assertEqual([k for _, k in first["cleanup"]], [k for _, k in second["cleanup"]])
        self.assertEqual((first["cleanup"][0], second["cleanup"][0]),
                         (("reset","D"),("managed","D")))
        self.assertNotEqual(first["cause"], second["cause"])

    def test_transfer_not_implicit_release(self):
        a = prepare(("ok",)*4, True)
        self.assertEqual((a["transferred"],a["cleanup"],a["prior"]), (list("ABCD"),[],"untouched"))

    def test_malformed(self):
        for cards, permit in [(("ok",),True), (("ok",)*4,"true"), (("ok","enlist","ok","x"),False)]:
            with self.subTest(cards=cards, permit=permit), self.assertRaises(ValueError):
                prepare(cards, permit)

    def test_independent_first_failure_and_conservation(self):
        worlds = 0
        for cards, permit in product(product(("enlist","ok","before"), repeat=4), (False,True)):
            pos = next((i for i, mode in enumerate(cards) if mode != "ok"), 4)
            prefix = list("ABCD"[:pos])
            attempted, acquired = prefix[:], prefix[:]
            transferred = []
            tail = []
            if pos != 4:
                failing = "ABCD"[pos]
                attempted.append(failing)
                cause = (failing, cards[pos])
                if cards[pos] == "enlist":
                    acquired.append(failing)
                    tail.append(("reset",failing))
            else:
                cause = None if permit else ("outer","denied")
            if cause is None:
                transferred = prefix
            else:
                tail.extend(("managed", n) for n in reversed(prefix))
            got = prepare(cards, permit)
            self.assertEqual((got["cause"],got["attempted"],got["acquired"],got["cleanup"],
                              got["transferred"],got["finalize_attempted"],got["prior"]),
                             (cause,attempted,acquired,tail,transferred,pos==4,"untouched"))
            charged = Counter(got["acquired"])
            charged.subtract(n for _, n in got["cleanup"])
            charged.subtract(got["transferred"])
            self.assertTrue(all(v == 0 for v in charged.values()))
            worlds += 1
        self.assertEqual(worlds,162)


if __name__ == "__main__":
    unittest.main()
