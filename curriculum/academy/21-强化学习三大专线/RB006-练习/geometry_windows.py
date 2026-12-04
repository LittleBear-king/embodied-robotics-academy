"""Teaching contact candidates only; no engine, forces, hardware or assets."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product
import sys
import unittest

@dataclass(frozen=True)
class Trial:
    version: str = "toy-rb006-v2"
    unit: str = "mm"
    visually: tuple = (10,10)
    proxy: tuple | None = (10,10)
    supported: bool = True
    first_ms: int = 0
    last_ms: int = 20

def intersect_linear(a,b,limit,start,end):
    """Exact time interval where the line from a to b is <= limit."""
    if a<=limit and b<=limit:
        return (F(start),F(end))
    if a>limit and b>limit:
        return None
    cross=F(start)+F((limit-a)*(end-start),b-a)
    return (F(start),cross) if a<=limit else (cross,F(end))

def check(x):
    if (x.version!="toy-rb006-v2" or x.unit!="mm" or type(x.first_ms) is not int
            or type(x.last_ms) is not int or not 0<=x.first_ms<x.last_ms
            or type(x.supported) is not bool):
        raise ValueError("contract")
    for data in (x.visually,x.proxy):
        if data is not None and (type(data) is not tuple or len(data)!=2
                                 or any(type(a) is not int for a in data)):
            raise ValueError("sample")
    if x.visually is None:
        raise ValueError("visual reference missing")
    visible=(x.visually[0]<=0,x.visually[1]<=0)
    if not x.supported:
        return "FILTERED",visible,None,None
    if x.proxy is None:
        return "UNKNOWN",visible,None,None
    a,b=x.proxy
    span=intersect_linear(a,b,0,x.first_ms,x.last_ms)
    return ("OVERLAP" if span is not None else "CLEAR"),visible,(a<=0,b<=0),span

BASE=Trial()
EXTENDED=replace(BASE,proxy=(-10,-10))
CROSS=replace(BASE,proxy=(10,-10))
FILTERED=replace(CROSS,supported=False)
UNKNOWN=replace(BASE,proxy=None)
FIX={"gap":BASE,"extended":EXTENDED,"moving":CROSS,"filtered":FILTERED,
     "missing":UNKNOWN,"touch":replace(BASE,proxy=(0,5))}

class Cases(unittest.TestCase):
    def test_four_layer_distinction(self):
        self.assertEqual(check(BASE),("CLEAR",(False,False),(False,False),None))
        self.assertEqual(check(EXTENDED),("OVERLAP",(False,False),(True,True),(F(0),F(20))))
        self.assertEqual(check(FILTERED),("FILTERED",(False,False),None,None))
        self.assertEqual(check(UNKNOWN),("UNKNOWN",(False,False),None,None))

    def test_crossing_and_exact_touch(self):
        self.assertEqual(check(CROSS)[3],(F(10),F(20)))
        self.assertEqual(check(FIX["touch"])[3],(F(0),F(0)))
        self.assertEqual(check(replace(CROSS,proxy=(-10,10)))[3],(F(0),F(10)))

    def test_interval_against_dense_oracle(self):
        for a,b,t in product(range(-4,5),range(-4,5),range(21)):
            observed=intersect_linear(a,b,0,0,20)
            self.assertEqual(observed is not None and observed[0]<=t<=observed[1],
                             a*(20-t)+b*t<=0)

    def test_between_samples(self):
        # Two linear segments: data at outer endpoints alone cannot reconstruct the dip.
        g=replace(BASE,last_ms=10,proxy=(5,-5))
        h=replace(BASE,first_ms=10,proxy=(-5,5))
        self.assertEqual((check(g)[3],check(h)[3]),((F(5),F(10)),(F(10),F(15))))
        self.assertIsNone(check(replace(BASE,proxy=(5,5)))[3])

    def test_bad_identity_time_and_units(self):
        for x in (replace(BASE,version="runtime"),replace(BASE,unit="m"),
                  replace(BASE,last_ms=0),replace(BASE,proxy=(False,1))):
            with self.assertRaises(ValueError):
                check(x)

    def test_earlier_proxy(self):
        q=Trial(visually=(15,-5),proxy=(5,-15))
        self.assertEqual(check(q)[3],(F(5),F(20)))
        self.assertEqual(intersect_linear(*q.visually,0,0,20),(F(15),F(20)))

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print("toy-rb006-v2: mm, ms; geometry only")
        for k,x in FIX.items():
            print(k,check(x))
        q=Trial(visually=(15,-5),proxy=(5,-15))
        print("early-proxy",check(q)[3],"visual",intersect_linear(*q.visually,0,0,20))
        print("same-outer-endpoints",
              check(replace(BASE,proxy=(5,5)))[3],
              check(replace(BASE,last_ms=10,proxy=(5,-5)))[3],
              check(replace(BASE,first_ms=10,proxy=(-5,5)))[3])
    else:
        unittest.main()
