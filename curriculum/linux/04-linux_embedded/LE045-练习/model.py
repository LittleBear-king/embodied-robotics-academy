"""Exact conservative bounds for a synthetic ADC only."""
from fractions import Fraction as F
from pathlib import Path
import json

FIXTURE = Path(__file__).with_name("cases.json")

def ratio_bounds(nums, gains):
    corners = [n / g for n in nums for g in gains]
    return min(corners), max(corners)

def solve(c):
    n,k = c["bits"],c["code"]
    if c["format"] != "raw" or type(n) is not int or not 1 <= n <= 16:
        return "reject",None,None
    count = 1 << n
    if k is not None and (type(k) is not int or not 0 <= k < count):
        return "reject",None,None
    a,b = c["epoch"],c["scale_epoch"]
    if a is not None and b is not None and a != b:
        return "reject",None,None
    intervals = [None if c[x] is None else tuple(map(F,c[x])) for x in ("ref","gain","bias")]
    for i,pair in enumerate(intervals):
        if pair is not None and (len(pair)!=2 or pair[0]>pair[1] or i<2 and pair[0]<=0):
            return "reject",None,None
    if k is None or a is None or b is None or None in intervals:
        return "unknown",None,None
    if k in (0,count-1):
        return "endpoint",None,None
    ref,gain,bias = intervals
    pin=(k*ref[0]/count,(k+1)*ref[1]/count)
    return "bounded",pin,ratio_bounds((pin[0]-bias[1],pin[1]-bias[0]),gain)

def threshold(bounds, limit):
    if bounds is None:
        return "unknown"
    lo,hi = bounds
    if lo>=limit:
        return "yes"
    return "no" if hi < limit else "unknown"

def report():
    cards=json.loads(FIXTURE.read_text())
    return {name:solve(cards["baseline"] | patch) for name,patch in cards["variants"].items()}

if __name__=="__main__":
    print(json.dumps(report(),default=str,sort_keys=True))
