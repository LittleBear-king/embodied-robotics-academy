"""Pure synthetic LDO workbook; units mV, uA, nW."""
from dataclasses import dataclass, replace
import unittest

@dataclass(frozen=True)
class Row:
    vin: int
    vout: int
    load: int
    ground: int
    dropout: int
    heat_limit: int
    independent: bool = True

def account(r):
    vals = (r.vin,r.vout,r.load,r.ground,r.dropout,r.heat_limit)
    if any(type(x) is not int or x < 0 for x in vals) or type(r.independent) is not bool:
        raise ValueError("nonnegative integer quantities and explicit topology required")
    if not r.independent:
        return "UNRESOLVED_BOUNDARY", None
    if r.vin-r.vout < r.dropout:
        return "REGULATION_UNPROVEN", None
    pin = r.vin*(r.load+r.ground)
    pout = r.vout*r.load
    heat = (r.vin-r.vout)*r.load + r.vin*r.ground
    assert pin == pout + heat
    return ("HEAT_OVER" if heat > r.heat_limit else "WITHIN_MODEL",
            (r.load+r.ground,pin,pout,heat))

def ground_interval(total, load):
    if any(not isinstance(v, tuple) or len(v)!=2 or
           any(type(x) is not int or x<0 for x in v) or v[0]>v[1]
           for v in (total,load)):
        raise ValueError("invalid current interval")
    return total[0]-load[1], total[1]-load[0]

class Cases(unittest.TestCase):
    def test_light_and_heavy(self):
        r=Row(5000,3300,10,20,300,100000000)
        self.assertEqual(account(r),("WITHIN_MODEL",(30,150000,33000,117000)))
        self.assertEqual(account(replace(r,load=100000)),("HEAT_OVER",
                         (100020,500100000,330000000,170100000)))
    def test_boundaries(self):
        r=Row(3600,3300,100,5,300,48000)
        self.assertEqual(account(r),("WITHIN_MODEL",(105,378000,330000,48000)))
        self.assertEqual(account(replace(r,vin=3599)),("REGULATION_UNPROVEN",None))
        self.assertEqual(account(replace(r,heat_limit=47999))[0],"HEAT_OVER")
        self.assertEqual(account(replace(r,independent=False)),("UNRESOLVED_BOUNDARY",None))
        self.assertEqual(account(replace(r,load=0))[1],(5,18000,0,18000))
    def test_negative_and_current_interval(self):
        r=Row(3600,3300,0,5,300,100000)
        for invalid in [replace(r,load=True),replace(r,ground=-1),
                        replace(r,independent=1),replace(r,vin=3.6)]:
            with self.assertRaises(ValueError): account(invalid)
        self.assertEqual(ground_interval((995,1005),(992,1002)),(-7,13))
        self.assertEqual(ground_interval((2,3),(5,6)),(-4,-2))
        with self.assertRaises(ValueError): ground_interval((2,1),(0,1))

if __name__ == "__main__":
    unittest.main()
