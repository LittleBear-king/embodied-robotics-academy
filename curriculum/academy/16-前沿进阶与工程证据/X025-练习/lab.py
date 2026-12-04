from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
import json
from pathlib import Path

A=(Q(9,10),Q(2,5),Q(3,4))
B=(Q(4,5),Q(4,5),Q(1,2))
D=tuple(a-b for a,b in zip(A,B))

def weighted(w,x):
    return sum(a*b for a,b in zip(w,x))

def run():
    grid=[tuple(Q(k,4) for k in (i,j,4-i-j)) for i in range(5) for j in range(5-i)]
    scores=[weighted(w,D) for w in grid]
    calls=Counter('positive' if s>0 else 'negative' if s<0 else 'zero' for s in scores)
    w0=(Q(1,2),Q(1,4),Q(1,4))
    w1=(Q(1,4),Q(1,2),Q(1,4))
    wo=(Q(1,3),)*3
    tie=(Q(4,5),Q(1,5),Q(0))
    def result(w):
        return list(map(str,(weighted(w,A),weighted(w,B),weighted(w,D))))
    return {'deltas':list(map(str,D)),'prespecified':result(w0),'hard_heavy':result(w1),
            'equal_tasks':result(wo),'boundary':result(tie),
            'unknown_hard_delta_bounds':list(map(str,(weighted(w0,D),weighted(w0,(D[0],Q(-1,5),D[2]))))),
            'grid':{'size':len(grid),'calls':dict(calls),'sum':str(sum(scores)),
                    'minimum':str(min(scores)),'maximum':str(max(scores))}}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
