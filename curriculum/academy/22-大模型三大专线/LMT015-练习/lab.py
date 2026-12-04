"""Document-frequency deletion sweep on line-based synthetic documents."""
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
import json
DOCS={"a":["欢迎","须戴护具","诊断甲","诊断甲"],
      "b":["欢迎","须戴护具","诊断乙"],
      "c":["欢迎","统计说明","诊断丙"],
      "d":["欢迎","统计说明","诊断丁"]}
KEEP={"须戴护具"}

def curve(docs, thresholds, protect=()):
    canon={k:[s.strip() for s in v if s.strip()] for k,v in docs.items()}
    n=len(canon); df=Counter(s for v in canon.values() for s in set(v))
    result=[]
    for raw in thresholds:
        t=F(raw)
        if not 0<t<=1: raise ValueError("threshold")
        removed={s for s,d in df.items() if F(d,n)>=t}
        final=removed-set(protect)
        kept={k:[s for s in v if s not in final] for k,v in canon.items()}
        sim=[]; pair_scores={}
        for a,b in combinations(sorted(kept),2):
            x,y=set(kept[a]),set(kept[b])
            if x|y:
                score=F(len(x&y),len(x|y)); sim.append(score)
                pair_scores.setdefault(a, {})[b]=str(score)
        result.append(dict(threshold=str(t),flagged=sorted(removed),removed=sorted(final),
            lines_removed=sum(map(len,canon.values()))-sum(map(len,kept.values())),
            empty=sum(not v for v in kept.values()),
            mean_pair_overlap=str(sum(sim)/len(sim)) if sim else None,
            pair_overlap=pair_scores,sentinel_kept=sum(s in protect for v in kept.values() for s in v)))
    return result

if __name__=="__main__":
    print(json.dumps(dict(protected=curve(DOCS,["1","3/4","1/2","1/4"],KEEP),unprotected=curve(DOCS,["1","1/2","1/4"])),ensure_ascii=False,indent=2))
