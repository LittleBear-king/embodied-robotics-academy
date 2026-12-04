from itertools import permutations
import unittest
from model import cases,replay

class Tests(unittest.TestCase):
    def test_receipts(self):
        rows=list(cases())
        self.assertEqual(len(rows),9)
        for n,a,b in rows:
            with self.subTest(case=n):
                self.assertEqual(a,b)

    def test_cleanup_requires_order(self):
        cfg=dict(version="paper-1",root="paper-root",program="paper-preview",readonly=True)
        seq=[("create","g",None),("start","g",None),("exit","g",7),("delete","g",None)]
        for events in permutations(seq):
            end=replay(cfg,events)[-1]
            self.assertEqual(end[-1] is not None, list(events)==seq)
        for code in (0,7,255):
            seq[2]=("exit","g",code)
            end=replay(cfg,seq)[-1]
            self.assertEqual(end,["ABSENT",0,None,code,["g","recycled-paper-token"]])
