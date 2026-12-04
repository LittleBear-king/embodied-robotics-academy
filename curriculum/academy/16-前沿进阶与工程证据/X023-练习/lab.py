from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
import json
from pathlib import Path

def resample(row,width,mode):
    n=len(row)
    if n % width:
        return {'status':'incompatible_length'}
    if mode=='plain':
        blocks=[row[i:i+width] for i in range(0,n,width)]
    else:
        blocks=[tuple(row[(i+j)%n] for j in range(width)) for i in range(n)]
    sums=Counter(map(sum,blocks))
    grid=Counter({0:1})
    for _ in range(n//width):
        step=Counter()
        for a,ac in grid.items():
            for b,bc in sums.items():
                step[a+b]+=ac*bc
        grid=step
    denom=sum(grid.values())
    center=Q(sum(s*c for s,c in grid.items()),denom*n)
    spread=sum(Q(c,denom)*(Q(s,n)-center)**2 for s,c in grid.items())
    def quant(p):
        cum=0
        for v,c in sorted(grid.items()):
            cum+=c
            if Q(cum,denom)>=p:
                return str(Q(v,n))
    return {'mean':str(center),'variance':str(spread),'q05_q95':[quant(Q(1,20)),quant(Q(19,20))],
            'distinct_totals':len(grid),'candidate_blocks':len(blocks)}

def run():
    row=(0,0,4,4,0,0,4,4)
    shift=row[1:]+row[:1]
    return {'plain':{str(k):resample(row,k,'plain') for k in (1,2,3,4,8)},
            'shifted_plain_2':resample(shift,2,'plain'),
            'circular_2':resample(row,2,'circular')}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
