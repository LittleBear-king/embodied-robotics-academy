from copy import deepcopy
from fractions import Fraction
from itertools import combinations_with_replacement,product
import json
from pathlib import Path
import unittest
from model import compare,measure

D=json.loads(Path(__file__).with_name("cases.json").read_text())


class PressurePaper(unittest.TestCase):
    def test_default_and_no_mutation(self):
        x=deepcopy(D)
        verdict,a,b,delta=compare(**x)
        self.assertEqual(verdict,"bounded")
        self.assertEqual(a,("complete",((9,11),(4,2),((Fraction(4,11),Fraction(4,9)),
                                                         (Fraction(2,11),Fraction(2,9))))))
        self.assertEqual(b,("complete",((10,12),(6,2),((Fraction(1,2),Fraction(3,5)),
                                                          (Fraction(1,6),Fraction(1,5))))))
        self.assertEqual(delta,(((Fraction(1,18),Fraction(13,55)),
                                 (Fraction(-1,18),Fraction(1,55))),("increase","unresolved")))
        self.assertEqual(x,D)

    def test_wrong_context(self):
        x=deepcopy(D);x["candidate"]["contract"][1]=16
        self.assertEqual(compare(**x)[0],"candidate-contract")
        x=deepcopy(D);x["candidate"]["key"][0]="其他范围"
        self.assertEqual(compare(**x)[0],"scope")
        x=deepcopy(D);x["candidate"]["end"]["key"][1]=4
        self.assertEqual(compare(**x)[2][0],"identity")

    def test_missing_duration_and_coverage(self):
        for name,key,value,out in (("coverage",None,None,"coverage"),("end",None,None,"missing"),
                ("end","time",[1,1],"duration"),("end","clock","钟乙","identity")):
            d=deepcopy(D)
            if key is None:d["candidate"][name]=value
            else:d["candidate"][name][key]=value
            self.assertEqual(compare(**d)[2][0],out)

    def test_counter_contract(self):
        for count in ([119,34],[120,35],[131,36]):
            d=deepcopy(D);d["candidate"]["end"]["total"]=count
            self.assertEqual(compare(**d)[2],("counter",None))

    def test_independent_discrete_times(self):
        spans=list(combinations_with_replacement(range(0,6),2))
        checked=0
        for (a,b),(c,d),s,f in product(spans,spans,range(5),range(3)):
            x=deepcopy(D["baseline"])
            x["start"]["time"]=[a,b];x["end"]["time"]=[c,d]
            x["start"]["total"]=[0,0];x["end"]["total"]=[s,f]
            elapsed={y-x for x in range(a,b+1) for y in range(c,d+1)}
            if any(t<=0 for t in elapsed):
                expected=("duration",None)
            elif f>s or any(s>t for t in elapsed):
                expected=("counter",None)
            else:
                rs=[]
                for c0 in (s,f):
                    intervals={Fraction(c0,t) for t in elapsed}
                    rs.append((min(intervals),max(intervals)))
                expected=("complete",((min(elapsed),max(elapsed)),(s,f),tuple(rs)))
            self.assertEqual(measure(x,"钟甲"),expected)
            checked+=1
        self.assertEqual(checked,6615)

    def test_bad_shape(self):
        d=deepcopy(D);d["baseline"]["end"]["time"]=[True,11]
        with self.assertRaises(ValueError):
            compare(**d)


if __name__=="__main__":
    unittest.main()
