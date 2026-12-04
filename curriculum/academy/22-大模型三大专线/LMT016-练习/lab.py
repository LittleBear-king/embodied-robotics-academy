"""Deterministic synthetic language accounting; no production quality scoring."""
from collections import Counter,defaultdict
from fractions import Fraction as F
from math import sqrt
import json
# label, score, task stratum. Score is fabricated, not a language judgement.
ROWS=[("zh",s,"report") for s in (9,8,7,6,6,5,8,7)]
ROWS += [("en",s,"report") for s in (8,7,6,5)]
ROWS += [("other",s,"short") for s in (6,5,5,4)]
ROWS += [("unknown",7,"short"),("mixed",5,"short")]

def wilson(k,n,z=1.959963984540054):
    if not 0<=k<=n or n<0: raise ValueError("inconsistent count")
    if n==0: return None
    p=k/n; adj=z*z/n
    m=(p+adj/2)/(1+adj)
    h=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+adj)
    return [round(max(0,m-h),6),round(min(1,m+h),6)]

def audit(rows,threshold):
    a=Counter(lang for lang,_,_ in rows)
    b=Counter(lang for lang,s,_ in rows if s>=threshold)
    by_stratum=defaultdict(lambda:[0,0])
    for lang,s,task in rows:
        x=by_stratum[(task,lang)]
        x[0]+=1; x[1]+=int(s>=threshold)
    total0,total1=sum(a.values()),sum(b.values())
    ratio=lambda v,n: str(F(v,n)) if n else None
    groups={l:dict(before=a[l],after=b[l],share_before=ratio(a[l],total0),
                    share_after=ratio(b[l],total1),retention=ratio(b[l],a[l]),
                    share_before_wilson=wilson(a[l],total0),
                    share_after_wilson=wilson(b[l],total1),
                    retention_wilson=wilson(b[l],a[l])) for l in sorted(a)}
    return dict(threshold=threshold,totals=[total0,total1],groups=groups,
        strata={f"{t}/{l}":v for (t,l),v in sorted(by_stratum.items())})
if __name__=="__main__":
    print(json.dumps({t:audit(ROWS,t) for t in (5,6,7,10)},indent=2))
