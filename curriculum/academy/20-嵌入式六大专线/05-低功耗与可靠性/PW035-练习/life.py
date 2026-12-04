"""Synthetic consecutive-checkpoint bounds, no extrapolation or hardware."""
from dataclasses import dataclass
import unittest

@dataclass(frozen=True)
class Sample:
    specimen: str
    batch: str
    contract: str
    age: int
    interval: tuple | None

def audit(rows,floor):
    if type(floor) is not int or floor<0: raise ValueError("invalid floor")
    grouped={}
    for x in rows:
        if (any(type(v) is not str or not v.strip() for v in
            (x.specimen,x.batch,x.contract)) or type(x.age) is not int or x.age<0):
            raise ValueError("invalid sample")
        w=x.interval
        if w is not None and (type(w) is not tuple or len(w)!=2 or
           any(type(n) is not int or n<0 for n in w) or w[0]>w[1]):
            raise ValueError("invalid interval")
        g=grouped.setdefault(x.specimen,{"metadata":(x.batch,x.contract),"ages":{}})
        if g["metadata"]!=(x.batch,x.contract) or x.age in g["ages"]:
            raise ValueError("incompatible or duplicate checkpoint")
        g["ages"][x.age]=w
    result={}
    for key,g in sorted(grouped.items()):
        known=[(a,w) for a,w in sorted(g["ages"].items()) if w is not None]
        lower=0
        while (w:=g["ages"].get(lower)) is not None and w[0]>=floor:
            lower+=1
        upper=min((a for a,w in known if w[1]<floor),default=None)
        result[key]=(known[-1] if known else None, lower, upper)
    return result

class Cases(unittest.TestCase):
    def test_bounds_and_intermediate_unknown(self):
        seq=[Sample("p","b","K",i,w) for i,w in
             enumerate(((99,101),(90,94),(78,83),(75,79)))]
        self.assertEqual(audit(seq,80),{"p":((3,(75,79)),2,3)})
        self.assertEqual(audit(seq[:-1],80)["p"],((2,(78,83)),2,None))
    def test_gap_and_later_recovery(self):
        seq=[Sample("p","b","K",a,w) for a,w in [(0,(80,80)),(2,(70,79)),(3,(80,90))]]
        self.assertEqual(audit(seq,80)["p"],((3,(80,90)),1,2))
        self.assertEqual(audit([],80),{})
        self.assertEqual(audit([Sample("z","b","K",0,None)],80)["z"],(None,0,None))
    def test_same_batch_not_same_item(self):
        a=Sample("a","b","K",0,(80,90))
        b=Sample("b","b","K",1,(90,95))
        self.assertEqual(audit([a,b],80),{"a":((0,(80,90)),1,None),"b":((1,(90,95)),0,None)})
        for other in (a,Sample("a","b","X",1,(80,90)),Sample("a","b","K",True,(80,90))):
            with self.assertRaises(ValueError): audit([a,other],80)

if __name__=="__main__":
    unittest.main()
