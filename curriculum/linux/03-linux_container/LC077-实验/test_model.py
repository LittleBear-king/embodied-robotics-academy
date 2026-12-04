from itertools import combinations, permutations
import unittest

from model import load, audit

D = load()
A = [r for r in D["events"] if r[0]=="a"]
B = [r for r in D["events"] if r[0]=="b"]

def q(n="a", end=12, rows=None, key=None):
    d = D if rows is None else dict(D,events=rows)
    return audit(d,D["key"] if key is None else key,n,end)

class Tests(unittest.TestCase):
    def test_fixed(self):
        for n, result in [("a",("adopted",8)),("b",("refused:backend_in",None)),
                           ("c",("unknown:peer_receive",None)),("d",("unknown:peer_adopt",None)),
                           ("e",("unknown:peer_send",None))]:
            self.assertEqual(q(n),result)
        self.assertEqual(q("d",13),("adopted",8))
        self.assertEqual(q(key=D["key"][:-1]+["new"]),("foreign",None))
        self.assertEqual(q(rows=A+A[:1]),("conflict",None))
        self.assertEqual(q(rows=A[:-1]+[["a","out",7,"peer_adopt","seen"]]),("conflict",None))
        self.assertEqual(q("b",rows=B+[["b","in",7,"guest_receive","seen"]]),("conflict",None))
        self.assertEqual(q("b",rows=B[:1]+[
            ["b","in",5,"backend_in","seen"],["b","in",7,"guest_receive","seen"],
            ["b","in",9,"guest_adopt","seen"]]),("adopted",7))
        for rows, end in [(A,False),(A+[["a","in",10,"backend_in","seen"]],12),
                          (A+[["a","out",10,"peer_adopt","refused"]],12)]:
            with self.assertRaises(ValueError):
                q(rows=rows,end=end)

    def test_cutoffs(self):
        for size in range(5):
            for keep in combinations(range(4),size):
                for end in range(12):
                    missing = next((r[3] for i,r in enumerate(A) if i not in keep or r[2]>=end), None)
                    self.assertEqual(q(rows=[A[i] for i in keep],end=end),
                                     ("adopted",8) if missing is None else ("unknown:"+missing,None))

    def test_order(self):
        for rows in permutations(A+B):
            self.assertEqual(q(rows=rows),("adopted",8))
            self.assertEqual(q("b",rows=rows),("refused:backend_in",None))

if __name__ == "__main__":
    unittest.main()
