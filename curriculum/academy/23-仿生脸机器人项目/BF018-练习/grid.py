"""Offline, synthetic local strain and signed depth observations, not material settings."""
import json
from fractions import Fraction as F

# A uniform 2x2 rest grid; each pair is (x,y,z) in imaginary length units.
REST=((0,0,0),(10,0,0),(0,10,0),(10,10,0))
# Integer fixture, measured along x only; sampled depth is independently supplied.
TRIALS={
    "smooth": {"stroke":2,"points":((0,0,0),(11,0,0),(0,10,0),(11,10,0))},
    "uneven": {"stroke":2,"points":((0,0,0),(12,0,0),(0,10,0),(10,10,0))},
    "depth_flag": {"stroke":2,"points":((0,0,0),(11,0,0),(0,10,1),(11,10,-1))},
}
def summarize(items):
    if set(items)!=set(TRIALS):
        return {"state":"missing_specimen"}
    if len({v["stroke"] for v in items.values()})!=1:
        return {"state":"different_stroke"}
    out={}
    for name,r in sorted(items.items()):
        q=r["points"]
        if len(q)!=4 or any(p is None or len(p)!=3 for p in q):
            return {"state":"missing_observation","specimen":name}
        horizontal=[]
        for a,b in ((0,1),(2,3)):
            base=REST[b][0]-REST[a][0]
            horizontal.append(F((q[b][0]-q[a][0])-base,base))
        depths=[p[2] for p in q]
        spread=max(horizontal)-min(horizontal)
        out[name]={"mean_projected_change":str(sum(horizontal)/2),
                   "spread":str(spread),"observed_depth_span":max(depths)-min(depths)}
    return {"state":"fictional_comparison","results":out}
if __name__=="__main__":
    print(json.dumps(summarize(TRIALS),sort_keys=True,indent=2))
