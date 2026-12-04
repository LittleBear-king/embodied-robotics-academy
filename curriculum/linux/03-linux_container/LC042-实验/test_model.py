import itertools
import unittest
from model import cases,replay

class Verify(unittest.TestCase):
    def test_receipts(self):
        rows=list(cases())
        self.assertEqual(len(rows),10)
        for n,a,b in rows:
            with self.subTest(n=n):
                self.assertEqual(a,b)

    def test_order_and_status(self):
        cfg=dict(root="paper-root",cwd="paper-work",argv=["paper-preview","inspect"],
                 env=[["MODE","demo"],["LOCALE","paper"]])
        prefix=[("prepare",None,None),("launch","a",None)]
        tail=[("exit","a",255),("reap","a",None),("stop",None,None),("cleanup",None,None)]
        for perm in itertools.permutations(tail):
            row=replay(cfg,prefix+list(perm))[-1]
            names=[x[0] for x in perm]
            wanted=names.index("exit")<names.index("reap")<names.index("cleanup") and names.index("stop")<names.index("cleanup")
            self.assertEqual(row[-1] is not None,wanted)
            if wanted:
                self.assertEqual(row,["CLEAN",0,None,{},{"a":255},[["a"],1]])
