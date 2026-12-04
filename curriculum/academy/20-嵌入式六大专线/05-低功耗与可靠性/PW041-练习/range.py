"""Synthetic positive-channel screening; not a hardware design tool."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
import unittest

@dataclass(frozen=True)
class Design:
    resistance_mohm:tuple
    gain:tuple
    offset_uv:tuple
    full_scale_uv:int
    bins:int

def evaluate(d, minimum_ma, peak_ma, required_codes):
    ints=(d.full_scale_uv,d.bins,minimum_ma,peak_ma,required_codes)
    if any(type(x) is not int or x<=0 for x in ints) or minimum_ma>peak_ma:
        raise ValueError("invalid range")
    for v,signed in [(d.offset_uv,True),(d.gain,False),(d.resistance_mohm,False)]:
        if (type(v) is not tuple or len(v)!=2 or any(type(x) is not int for x in v)
                or v[0]>v[1] or (not signed and v[0]<=0)):
            raise ValueError("invalid tolerance")
    def edges(i):
        vals=[i*r*g+o for r,g,o in product(d.resistance_mohm,d.gain,d.offset_uv)]
        return min(vals),max(vals)
    def code(v):
        # Uniform bins; full-scale is a clipping boundary, not an extra code.
        return min(d.bins-1,max(0,(v*d.bins)//d.full_scale_uv))
    small,peak=edges(minimum_ma),edges(peak_ma)
    resolution="PASS" if code(small[0])>=required_codes else "FAIL" if code(small[1])<required_codes else "OPEN"
    saturation="PASS" if peak[1]<d.full_scale_uv else "FAIL" if peak[0]>=d.full_scale_uv else "OPEN"
    return (resolution,saturation),{"small_uv":small,"peak_uv":peak,
           "small_codes":tuple(map(code,small)),"step_uv":F(d.full_scale_uv,d.bins)}

class Cases(unittest.TestCase):
    def test_equal_and_one_step(self):
        d=Design((2,2),(5,5),(0,0),1000,10)
        self.assertEqual(evaluate(d,10,99,1)[0],("PASS","PASS"))
        self.assertEqual(evaluate(d,9,100,1)[0],("FAIL","FAIL"))
    def test_tolerances_and_two_sides(self):
        d=Design((1,2),(5,5),(-5,5),1000,10)
        s,info=evaluate(d,11,101,1)
        self.assertEqual(s,("OPEN","OPEN"))
        self.assertEqual((info["small_uv"],info["peak_uv"]),((50,115),(500,1015)))
        d=Design((2,2),(5,5),(-1,-1),1000,10)
        self.assertEqual(evaluate(d,10,100,1)[0],("FAIL","PASS"))
        self.assertEqual(evaluate(d,11,101,1)[0],("PASS","FAIL"))
    def test_invalid(self):
        d=Design((1,1),(1,1),(0,0),100,4)
        for q in [(True,2,1),(3,2,1),(1,2,0)]:
            with self.assertRaises(ValueError): evaluate(d,*q)
if __name__=="__main__":
    unittest.main()
