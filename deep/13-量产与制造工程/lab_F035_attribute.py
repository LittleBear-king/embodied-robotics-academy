"""Synthetic visual attributes: agreement is not reference accuracy."""
from fractions import Fraction as Q
import unittest


CATS=("P","F")
IDS=tuple("p"+str(i) for i in range(1,5))+tuple("f"+str(i) for i in range(1,5))+tuple("b"+str(i) for i in range(1,5))
TRUTH=dict(zip(IDS,"PPPPFFFFPPFF"))
EDGE=frozenset(IDS[-4:])
A1=dict(zip(IDS,"PPPPFFFFPFPF"))
A2=dict(zip(IDS,"PPPPFFFFPPPF"))
B1=dict(zip(IDS,"PPPPFFFFPPPP"))
B2=dict(zip(IDS,"PPPPFFFFPFPF"))


def confusion(first,second,ids):
    ids=tuple(ids)
    if not ids or len(set(ids))!=len(ids):
        raise ValueError("distinct nonempty case census required")
    out=[[0,0],[0,0]]
    for i in ids:
        if i not in first or i not in second:
            raise ValueError("missing classification: retain review record")
        if first[i] not in CATS or second[i] not in CATS:
            raise ValueError("unadjudicated label cannot be silently treated as P/F")
        out[CATS.index(first[i])][CATS.index(second[i])]+=1
    return tuple(tuple(row) for row in out)


def paired(table):
    (a,b),(c,d)=table
    n=a+b+c+d
    if not n:
        raise ValueError("undefined on empty panel")
    po=Q(a+d,n)
    pe=Q((a+b)*(a+c)+(c+d)*(b+d),n*n)
    return po,pe,None if pe==1 else (po-pe)/(1-pe)


class Lab(unittest.TestCase):
    def test_reference_and_between_observer_are_different(self):
        self.assertEqual(confusion(TRUTH,A1,IDS),((5,1),(1,5)))
        self.assertEqual(confusion(TRUTH,B1,IDS),((6,0),(2,4)))
        self.assertEqual(confusion(A1,B1,IDS),((6,0),(2,4)))
        self.assertEqual(paired(confusion(A1,B1,IDS))[0],Q(5,6))
        self.assertEqual((A1["b3"],B1["b3"],TRUTH["b3"]),("P","P","F"))

    def test_boundary_stratum_localizes_disagreement(self):
        self.assertEqual(paired(confusion(A1,B1,EDGE))[0],Q(1,2))
        self.assertEqual(paired(confusion(A1,B1,set(IDS)-EDGE))[0],1)
        self.assertEqual(set(i for i in IDS if A1[i]!=B1[i]),{"b2","b4"})

    def test_repeats_are_not_between_observer_agreement(self):
        self.assertEqual(paired(confusion(A1,A2,IDS))[0],Q(11,12))
        self.assertEqual(paired(confusion(B1,B2,IDS))[0],Q(5,6))
        self.assertEqual(paired(confusion(A2,B2,IDS))[0],Q(11,12))

    def test_same_raw_agreement_different_marginal_agreement(self):
        self.assertEqual(paired(((46,4),(4,46))),(Q(23,25),Q(1,2),Q(21,25)))
        self.assertEqual(paired(((90,4),(4,2))),(Q(23,25),Q(1109,1250),Q(41,141)))
        self.assertEqual(paired(((100,0),(0,0))),(1,1,None))

    def test_all_agree_and_all_can_be_wrong(self):
        wrong={"x":"P","y":"P"}
        ref={"x":"F","y":"F"}
        self.assertEqual(paired(confusion(wrong,wrong,ref))[0],1)
        self.assertEqual(paired(confusion(ref,wrong,ref))[0],0)

    def test_boundary_unknown_and_missing_are_not_binary_values(self):
        with self.assertRaisesRegex(ValueError,"unadjudicated"):
            confusion(dict(TRUTH,b3="review"),A1,IDS)
        partial=A1.copy()
        del partial["b3"]
        with self.assertRaisesRegex(ValueError,"missing"):
            confusion(TRUTH,partial,IDS)
        with self.assertRaises(ValueError):
            confusion(TRUTH,A1,("b3","b3"))


if __name__=="__main__":
    p=confusion(A1,B1,IDS)
    print("synthetic only: A/B",p,"agreement/marginal/kappa",paired(p),
          "boundary agreement",paired(confusion(A1,B1,EDGE))[0],flush=True)
    unittest.main(verbosity=2)
