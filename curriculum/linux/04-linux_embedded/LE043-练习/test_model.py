from itertools import product
import unittest
from model import analyze, assess, waveform, SPEC

class ContractTests(unittest.TestCase):
    def test_mode_table(self):
        self.assertEqual([waveform(n) for n in range(4)], [
            (0,"rise","fall","rise"),(0,"rise","fall","fall"),
            (1,"fall","rise","fall"),(1,"fall","rise","rise")])
        with self.assertRaises(ValueError):
            waveform(4)
    def test_spans(self):
        report = analyze()
        self.assertEqual(report["window_us"],"15")
        self.assertEqual(report["cases"]["good"]["spans"],
                         [("command",0,8),("wait",8,16),("response",16,40)])
    def test_mutants(self):
        c = analyze()["cases"]
        self.assertEqual({k:v["state"] for k,v in c.items()},
                         dict(good="pass",same_edge_wrong_mode="reject",
                              unknown_cs="unknown",unsupported="reject",
                              split="reject",partial_slot="reject",missing_wait="reject"))
        self.assertEqual((c["same_edge_wrong_mode"]["cycles"],
                          c["partial_slot"]["cycles"],c["missing_wait"]["cycles"]),(40,None,32))
    def test_exhaustive(self):
        worlds = list(product(range(4),("low","high",None),(True,False,None),
                              (True,False,None),(True,False,None),(False,True,None)))
        possible = set(product((3,),("low",None),(True,None),(True,None),(True,None),(False,None)))
        optimal = {(3,"low",True,True,True,False)}
        for key in worlds:
            m,c,s,a,b,d = key
            expected = "pass" if key in optimal else "unknown" if key in possible else "reject"
            rows = [SPEC[i][:-1] + (h,) for i,h in enumerate((a,b,d))]
            self.assertEqual(assess(m,c,s,rows)["state"],expected,key)
        self.assertEqual(len(worlds),972)
    def test_clock_slot_oracle(self):
        for words in range(1,17):
            for bits,slot in [(8,1),(12,2)]:
                expected = len(list(product(range(words),range(bits))))
                self.assertEqual(assess(3,"low",True,[("response",bits,words*slot,False)])["cycles"],
                                 expected)
    def test_missing_length(self):
        rows = SPEC[:-1] + (("response",12,None,False),)
        self.assertEqual(assess(3,"low",True,rows)["state"],"unknown")
        self.assertEqual(assess(0,"low",True,rows)["state"],"reject")
