"""Audit one synthetic split manifest; no media or device access."""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
def audit(rows):
    seen=set()
    episodes=defaultdict(set)
    poses=defaultdict(list)
    timeline=defaultdict(list)
    for row in rows:
        if type(row) is not dict or set(row)!={"clip","origin","episode","split","start","poses"}: raise ValueError("bad fields")
        c,o,e,s,t,p=(row[k] for k in ("clip","origin","episode","split","start","poses"))
        if any(type(v) is not str or not v.strip() for v in (c,o,e,s)) or c in seen or s not in ("train","test"): raise ValueError("bad identity")
        if type(t) is not int or t<0 or type(p) is not list or not p: raise ValueError("bad timeline")
        seen.add(c)
        k=(o,e); episodes[k].add(s)
        timeline[k].append((c,s,t,t+len(p)))
        for i,q in enumerate(p):
            if type(q) is not list or len(q)!=2 or any(type(x) is not int for x in q): raise ValueError("bad pose")
            poses[tuple(q)].append((c,s,t+i))
    intersections=[]
    for (o,e), clips in sorted(timeline.items()):
        for a,b in combinations(sorted(clips),2):
            if a[1]==b[1]: continue
            lo,hi=max(a[2],b[2]),min(a[3],b[3])
            if lo<hi: intersections.append({"episode":[o,e],"clips":[a[0],b[0]],"shared_ticks":[lo,hi]})
    return {"same_episode":[list(k) for k,v in sorted(episodes.items()) if len(v)>1],
            "interval_overlaps":intersections,
            "pose_matches":[{"pose":list(p),"hits":[list(h) for h in sorted(v)]}
                            for p,v in sorted(poses.items()) if len({r[1] for r in v})>1]}
def load(): return json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))
if __name__=="__main__": print(json.dumps(audit(load()),indent=2))
