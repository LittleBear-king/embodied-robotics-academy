import unittest
from itertools import product,permutations
from model import fixture,review

class TestReceipts(unittest.TestCase):
    def test_fixed(self):
        f=fixture(); r=f["rows"]
        before=review(**dict(f,cutoff=11))
        self.assertEqual(before["operation"],"pending")
        self.assertEqual(before["cancel"],"cancel-ok")
        self.assertEqual(before["buffer"],"keep")
        self.assertEqual(before["foreign"],[("r1","op")])
        after=review(**f)
        self.assertEqual((after["operation"],after["buffer"]),("stopped","retire-paper"))
        for order in permutations(r):
            self.assertEqual(review(**dict(f,rows=order)),after)
        self.assertFalse(review(**dict(f,rows=[r[0],["r2","op",9,"data"]]))["consistent"])
        with self.assertRaises(ValueError):
            review(**dict(f,rows=r+r[:1]))
        with self.assertRaises(ValueError):
            review(**dict(f,rows=[["r2","req",7,"stopped"]]))

    def test_grid(self):
        for op,can,ot,ct,cut,dead in product(
            (None,"data","failed","stopped"),(None,"cancel-ok","too-late","not-found"),
            range(3),range(3),range(4),range(4)):
            a=op is not None and ot<cut
            b=can is not None and ct<cut
            rows=([["r2","op",ot,op]] if op else [])+([["r2","req",ct,can]] if can else [])
            want_adopt=("unproved" if not a else "no-result" if op!="data" else
                        "adopt" if ot<dead else "expired")
            consistent=not (a and b and can=="cancel-ok" and op!="stopped")
            if not consistent:
                want_adopt="quarantine"
            got=review("r2","op","req",dead,cut,rows[::-1])
            self.assertEqual((got["operation"],got["cancel"],got["adoption"],got["buffer"],got["consistent"]),
                             (op if a else "pending",can if b else "pending",want_adopt,
                              "retire-paper" if a and consistent else "keep",consistent))
