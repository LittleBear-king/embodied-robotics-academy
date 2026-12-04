import unittest
from itertools import permutations
from model import cases,replay

class Verify(unittest.TestCase):
    def test_fixtures(self):
        data=list(cases())
        self.assertEqual(len(data),9)
        for n,a,b in data:
            with self.subTest(case=n):
                self.assertEqual(a,b)

    def test_receipt_from_complete_chain_only(self):
        # Fixed creation; vary the remaining five event positions.
        prefix=[("create","g","c",None),("complete","g","c",0)]
        seq=[("start","g","s",None),("complete","g","s",0),
             ("exit","g",None,7),("delete","g","d",None),("complete","g","d",0)]
        for p in permutations(seq):
            got=replay(prefix+list(p))[-1]
            self.assertEqual(got,[["g","d",7]] if list(p)==seq else [])

    def test_ticket_cannot_be_reassigned_within_generation(self):
        events=[("create","g","c",None),("complete","g","c",0),
                ("start","g","c",None),("start","g","s",None),
                ("complete","g","s",0),("exit","g",None,0),
                ("delete","g","s",None),("delete","g","d",None),
                ("complete","g","s",0),("complete","g","d",0),
                ("complete","g","d",0)]
        rows,active,code,receipt=replay(events)
        self.assertEqual([rows[i][1] for i in (2,6,8,10)],
                         ["IDENTITY","IDENTITY","UNMATCHED","UNMATCHED"])
        self.assertEqual((active,code,receipt),(None,None,[["g","d",0]]))
