from dataclasses import replace
from itertools import product
import unittest
from trace_model import Manifest, audit, canonical, digest

REF = Manifest("paper-A","b6a98d9ce9a2d9149288fa3df42d377c3e42737afdcdaf714e33c0a100b51060",
               "note-A","71a09af2e7cd034bd0efc24446469c4dcb3fa844eba858dde3a85320c4f0bf07")
GOOD = (("quota","one"),("mode","quiet"))
BAD = (("quota","one"),("mode","detail"))
GOOD_BYTES = b"alpha\n"
BAD_BYTES = b"omega\n"

class Review(unittest.TestCase):
    def test_golden_bytes(self):
        self.assertEqual(canonical(GOOD),b"mode=quiet\nquota=one\n")
        self.assertEqual(canonical(GOOD[::-1]),b"mode=quiet\nquota=one\n")
        self.assertEqual(digest(GOOD_BYTES),REF.artifact)
        self.assertEqual(digest(BAD_BYTES),"3eeb0cea8bf176427633a47a62ee8c813844d574d48554a0d715e12dcbbaeda6")
        self.assertEqual(digest(canonical(BAD)),"d9db2b5a58e6b7434b42d6272adeb7720ff40e1490fd5633779d84228812fd13")

    def test_independent_possible_worlds(self):
        worlds = tuple(product((True,False),repeat=3))
        grade = {frozenset((False,)):"piece_mismatch",
                 frozenset((False,True)):"await_evidence",frozenset((True,)):"paper_trace_matches"}
        choices = ((GOOD_BYTES,BAD_BYTES,None),("note-A","note-B",None),(GOOD,BAD,None))
        marks = ("match","different","missing")
        counts = [0,0,0]
        for i,j,k in product(range(3),repeat=3):
            controls = (i,j,k)
            alternatives = [w for w in worlds if all(p == 2 or bit == (p == 0)
                            for p,bit in zip(controls,w))]
            expect = grade[frozenset(all(w) for w in alternatives)]
            self.assertEqual(audit("paper-A",REF,choices[0][i],choices[1][j],choices[2][k]),
                             (expect,tuple(marks[n] for n in controls)))
            counts[("piece_mismatch","await_evidence","paper_trace_matches").index(expect)] += 1
        self.assertEqual(counts,[19,7,1])

    def test_labels_not_scope(self):
        self.assertEqual(audit("paper-A",REF,BAD_BYTES,"note-A",GOOD),
                         ("piece_mismatch",("different","match","match")))
        self.assertEqual(audit("paper-A",REF,GOOD_BYTES,None,GOOD),
                         ("await_evidence",("match","missing","match")))
        self.assertEqual(audit("paper-A",REF,GOOD_BYTES,"note-A",BAD),
                         ("piece_mismatch",("match","match","different")))

    def test_rejects_wrong_or_ambiguous(self):
        for call in (("paper-B",REF,GOOD_BYTES,"note-A",GOOD),
                     ("paper-A",REF,bytearray(GOOD_BYTES),"note-A",GOOD),
                     ("paper-A",REF,GOOD_BYTES,"note-A",GOOD+GOOD[:1]),
                     ("paper-A",REF,GOOD_BYTES,"note-A",GOOD[:1]),
                     ("paper-A",REF,GOOD_BYTES,"note-A",GOOD+(("mode","Quiet"),)),
                     ("paper-A",replace(REF,artifact="00"),GOOD_BYTES,"note-A",GOOD)):
            with self.assertRaises(ValueError):
                audit(*call)
if __name__ == "__main__":
    unittest.main()
