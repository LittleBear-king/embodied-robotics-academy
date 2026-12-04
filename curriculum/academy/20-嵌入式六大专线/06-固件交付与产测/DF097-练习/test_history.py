import unittest
from itertools import product
from history import Event,append,report

def e(uid,kind,result="",parent="",unit="a",reason=""):
    return Event(uid,unit,kind,result,parent,reason)

class Ledger(unittest.TestCase):
    def test_known_history(self):
        first=append((),e("1","first","fail"))
        final=append(append(first,e("2","retry","ok","1")),
                     e("3","manual",parent="2",reason="paper-review"))
        self.assertEqual(report(first),(1,0,1,0,0))
        self.assertEqual(report(final),(1,0,2,1,1))
        self.assertEqual(final[:1],first)
        self.assertEqual(final[0].result,"fail")

    def test_grid(self):
        for f,r in product(("ok","fail","unknown"),repeat=2):
            history=append((),e("1","first",f))
            history=append(history,e("2","retry",r,"1"))
            tagged=append(history,e("3","manual",parent="2",reason="paper-review"))
            self.assertEqual(report(history),(1,int(f=="ok"),2,
                                             sum(v=="ok" for v in (f,r)),0))
            self.assertEqual(report(tagged)[:4],report(history)[:4])
            self.assertEqual(report(tagged)[4],1)

    def test_bad_links_and_reason(self):
        prefix=append((),e("1","first","fail"))
        for invalid in (e("2","retry","ok","missing"),e("2","retry","ok","1","b"),
                        e("2","manual",parent="1"),
                        e("2","manual","ok","1",reason="paper-review"),
                        e("1","retry","ok","1"),e("2","first","ok")):
            with self.assertRaises(ValueError):
                append(prefix,invalid)

    def test_interleaving_and_replay(self):
        old=e("1","first","fail")
        h=append(append((),old),e("2","first","ok",unit="b"))
        self.assertEqual(append(h,old),h)
        h=append(h,e("3","retry","unknown","1"))
        self.assertEqual(report(h),(2,1,3,1,0))
        with self.assertRaises(ValueError):
            append(append(h,e("4","manual",parent="3",reason="paper-review")),
                   e("5","retry","ok","4"))
