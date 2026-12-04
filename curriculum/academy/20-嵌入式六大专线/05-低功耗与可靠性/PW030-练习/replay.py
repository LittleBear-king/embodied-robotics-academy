"""Synthetic timing labels. No hardware, network, or measured data."""
from dataclasses import dataclass
import unittest

@dataclass(frozen=True)
class Label:
    key: str
    domain: str
    window: tuple | None
    basis: str = "SYNTHETIC"

def review(labels, projects):
    if len({x.key for x in labels})!=len(labels):
        raise ValueError("duplicate label")
    table={x.key:x for x in labels}
    for x in labels:
        t=x.window
        if (not x.key or not x.domain or
            x.basis not in {"SYNTHETIC","UNMEASURED"} or
            ((x.basis=="UNMEASURED")!=(t is None)) or
            (t is not None and (type(t) is not tuple or len(t)!=2 or
             any(type(v) is not int or v<0 for v in t) or t[0]>t[1]))):
            raise ValueError("invalid label")
    out={}
    for key,a,b,limit in projects:
        if (not key or key in out or a not in table or b not in table or a==b
            or type(limit) is not int or limit<0):
            raise ValueError("invalid project")
        u,v=table[a].window,table[b].window
        if u is None or v is None:
            out[key]=("UNMEASURED",None)
            continue
        lo,hi=v[0]-u[1],v[1]-u[0]
        out[key]=("PASS" if 0<=lo and hi<=limit else
                  "FAIL" if hi<0 or lo>limit else "INDETERMINATE",(lo,hi))
    status=("FAIL" if any(s=="FAIL" for s,_ in out.values()) else
            "INCOMPLETE" if not out or any(s!="PASS" for s,_ in out.values()) else
            "PASS_SYNTHETIC")
    return status,out

class TestReplay(unittest.TestCase):
    def test_normal_and_cutoff(self):
        a=Label("core","logic",(3,4))
        b=Label("release","supervisor",(6,7))
        self.assertEqual(review([a,b],[("start","core","release",4)]),
                         ("PASS_SYNTHETIC",{"start":("PASS",(2,4))}))
        self.assertEqual(review([a,b],[("start","core","release",3)])[1]["start"][0],
                         "INDETERMINATE")
        self.assertEqual(review([a,b],[("start","core","release",1)])[0],"FAIL")
    def test_missing_and_reversal(self):
        a=Label("core","logic",(3,4))
        b=Label("release","supervisor",None,"UNMEASURED")
        self.assertEqual(review([a,b],[("start","core","release",4)]),
                         ("INCOMPLETE",{"start":("UNMEASURED",None)}))
        c=Label("release","supervisor",(0,2))
        self.assertEqual(review([a,c],[("start","core","release",4)])[0],"FAIL")
    def test_schema_and_equal(self):
        a=Label("core","logic",(3,3))
        b=Label("release","supervisor",(3,3))
        self.assertEqual(review([a,b],[("start","core","release",0)])[0],"PASS_SYNTHETIC")
        self.assertEqual(review([],[]),("INCOMPLETE",{}))
        for ls,ps in [([a,a],[]),([a],[("x","core","bogus",2)]),
                      ([Label("a","logic",None)],[])]:
            with self.assertRaises(ValueError): review(ls,ps)
if __name__=="__main__":
    unittest.main()
