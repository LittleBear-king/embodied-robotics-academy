from unittest import TestCase,main
from pairing import *
class T(TestCase):
    def test_fixture(self):
        self.assertEqual(list(solve()),[("exact_lower",5,5,"certain"),("whole_band",5,12,"certain"),("partial_upper",9,14,"possible"),("too_early",-1,4,"outside"),("unknown_domain",None,None,"incomparable_clock"),("signed_span",-4,5,"possible"),("touch_upper",12,14,"possible")])
    def test_upper_exact(self): self.assertEqual(classify((0,0),(12,12),"r","r"),(12,12,"certain"))
    def test_too_late(self): self.assertEqual(classify((0,0),(13,20),"r","r")[-1],"outside")
    def test_offset_invariance(self):
        self.assertEqual(classify((100,105),(111,119),"r","r"),classify((0,5),(11,19),"r","r"))
    def test_different_clock(self): self.assertEqual(classify((0,0),(8,8),"boot-a","boot-b"),(None,None,"incomparable_clock"))
    def test_validation(self):
        for kw in ((True,2),(5,1)):
            with self.assertRaises(ValueError): classify(kw,(7,8),"r","r")
    def test_brute(self):
        for a,b in [((1,4),(6,7)),((2,2),(1,1)),((5,9),(4,13))]:
            z=[y-x for x in range(a[0],a[1]+1) for y in range(b[0],b[1]+1)]
            self.assertEqual(classify(a,b,"r","r")[:2],(min(z),max(z)))
if __name__=="__main__": main()
