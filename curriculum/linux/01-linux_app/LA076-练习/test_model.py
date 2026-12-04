import unittest
from itertools import product
from model import fixture,review

class TestStatic(unittest.TestCase):
    def test_fixed(self):
        f=fixture(); r=f["object"]
        a=review(r,**f["modes"]["ready"]); b=review(r,**f["modes"]["missing-interpreter"])
        self.assertEqual(a,("atlas","matched",{"libshape.so":("candidate","red"),"libclock.so":("candidate","blue")},"static-candidates"))
        self.assertEqual(b,("atlas","missing",a[2],"interpreter-block"))
        with self.assertRaises(ValueError):
            review(dict(r,needed=["a/b"]),{},[])
        with self.assertRaises(ValueError):
            review(r,{},[["s","x","a"],["s","x","b"]])

    def test_grid(self):
        r={"name":"s","abi":"a","interp":"/paper/l","needed":["x","y"]}
        for ls,x,y in product(range(3),range(5),range(5)):
            rows=[]
            for n,k in (("x",x),("y",y)):
                if k in (1,3,4): rows.append(("left",n,"a" if k!=4 else "b"))
                if k in (2,3,4): rows.append(("right",n,"a" if k!=2 else "b"))
            loaders={} if ls==0 else {"/paper/l":"a" if ls==1 else "b"}
            expected=(("missing",None),("candidate","left"),("wrong-abi",None),("ambiguous",None),("candidate","right"))
            want="interpreter-block" if ls!=1 else "static-candidates" if x in (1,4) and y in (1,4) else "direct-evidence-block"
            for rs in (rows,rows[::-1]):
                got=review(r,loaders,rs)
                self.assertEqual(got,("s",("missing","matched","wrong-abi")[ls],{"x":expected[x],"y":expected[y]},want))
