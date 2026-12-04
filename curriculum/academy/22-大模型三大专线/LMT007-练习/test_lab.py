import unittest
from lab import *
class SlidingTargets(unittest.TestCase):
    def test_counts(self):
        r=audit([("duck","BaaaaE")],4,2)
        self.assertEqual((len(r),sum(x["keep"] for x in r)),(7,5))
        self.assertEqual([x["key"] for x in r if x["multiplicity"]>1 and x["keep"]],[("duck",3),("duck",5)])
    def test_same_text_not_same_identity(self):
        r=audit([("a","Baa"),("b","Baa")],4,2)
        self.assertEqual(sum(x["keep"] for x in r),4)
    def test_owner_changes_context_not_count(self):
        args=([("duck","BaaaaE")],4,2)
        f=lambda p:{r["key"]:r["history"] for r in audit(*args,p) if r["keep"]}
        a,b=f("richest"),f("last")
        self.assertEqual(a.keys(),b.keys()); self.assertGreater(a["duck",3],b["duck",3])
    def test_enumeration(self):
        for n in range(25):
            for w in range(2,10):
                for stride in range(1,w):
                    r=audit([("x","a"*n)],w,stride)
                    self.assertEqual(Counter(x["key"][1] for x in r if x["keep"]),
                                     Counter(range(1,n)))
    def test_reject_no_predecessor(self):
        with self.assertRaises(ValueError): windows(5,4,4)
    def test_reject_same_id(self):
        with self.assertRaises(ValueError): audit([("a","Ba"),("a","Ba")],4,2)
if __name__=="__main__":unittest.main()
