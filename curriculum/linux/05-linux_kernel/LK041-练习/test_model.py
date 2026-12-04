import itertools
import unittest
from model import PaperVFS, report

class TestPaperVFS(unittest.TestCase):
    def test_examples(self):
        x=report()
        self.assertEqual(x["offset"]["returns"][4:],["AB","C","A","A","DE"])
        self.assertEqual(x["reuse"]["returns"],[1,0,1,None,2,None,0,"OLD","NEW",None])
        self.assertEqual(x["reuse"]["final"]["objects"],{2:"NEW"})
        self.assertEqual(x["fork"]["returns"][3:],["a","b",None,0,"a","c"])
        self.assertEqual(x["eof"]["returns"][3:],[10,"",1,"y"])
        self.assertEqual(x["links"]["returns"][4:],[None,"Z",None])
        self.assertEqual(x["links"]["final"]["objects"],{})

    def test_offset_cartesian(self):
        n=0
        for a,b,c,which,kind in itertools.product(range(5),range(5),range(5),range(3),("read","pread")):
            x=PaperVFS()
            x.step("publish","k","WXYZ")
            x.step("open","P","k")
            x.step("dup","P",0)
            x.step("open","P","k")
            x.step("seek","P",0,a)
            x.step("seek","P",2,b)
            q=int(which==2)
            model=[a,b]
            data="WXYZ"
            if kind=="read":
                expected="".join(data[j] for j in range(len(data)) if model[q]<=j<model[q]+c)
                model[q]+=len(expected)
                self.assertEqual(x.step("read","P",which,c),expected)
            else:
                expected="".join(data[j] for j in range(len(data)) if a<=j<a+c)
                self.assertEqual(x.step("pread","P",which,a,c),expected)
            self.assertEqual([y[1] for y in x.descriptions.values()],model)
            n+=1
        self.assertEqual(n,750)

    def test_release_permutations(self):
        for order in itertools.permutations((("P",0),("P",1),("C",0))):
            x=PaperVFS()
            i=x.step("publish","scratch","S")
            x.step("open","P","scratch")
            x.step("fork","P","C")
            x.step("dup","P",0)
            x.step("unlink","scratch")
            for j,(p,slot) in enumerate(order):
                x.step("close",p,slot)
                self.assertEqual(i in x.snapshot()["objects"],j<2)

    def test_unlink_no_holder(self):
        x=PaperVFS()
        x.step("publish","name","S")
        x.step("unlink","name")
        self.assertFalse(x.data)
        with self.assertRaisesRegex(ValueError,"path"):
            x.step("open","P","name")

    def test_lowest_free_namespaced(self):
        x=PaperVFS()
        x.step("publish","a","abc")
        for i in range(4):
            self.assertEqual(x.step("open","P","a"),i)
        x.step("fork","P","C")
        x.step("close","P",1)
        x.step("close","P",3)
        self.assertEqual(x.step("open","P","a"),1)
        self.assertEqual(x.step("dup","P",0),3)
        self.assertEqual(x.step("open","C","a"),4)

    def test_invalid_mutations(self):
        x=PaperVFS()
        x.step("publish","a","abc")
        x.step("open","P","a")
        old=x.snapshot()
        for op in (("publish","a","S"),("open","P","missing"),("close","P",5),("read","P",True,1),
                   ("pread","P",0,-1,1),("seek","P",0,-8),("fork","P","P"),("close","P",0,9)):
            with self.assertRaises(ValueError):
                x.step(*op)
            self.assertEqual(x.snapshot(),old)

if __name__=="__main__":
    unittest.main()
