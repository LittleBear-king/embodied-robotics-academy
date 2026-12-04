from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

METHODS=('raw','bonferroni','holm','bh')
def reject(row,method):
    order=sorted(range(len(row)),key=row.__getitem__)
    if method=='raw':
        return [i for i in order if row[i]<=4]
    if method=='bonferroni':
        return [i for i in order if row[i]<=1]
    if method=='holm':
        picked=[]
        for j,i in enumerate(order):
            if row[i]*(4-j)>4:
                break
            picked.append(i)
        return picked
    k=max((j for j,i in enumerate(order,1) if row[i]<=j),default=0)
    return order[:k]

def run_worlds(worlds,null_ids):
    counts={m:Counter() for m in METHODS}
    n=0
    for row in worlds:
        n+=1
        for m in METHODS:
            picked=reject(row,m)
            v=sum(i in null_ids for i in picked)
            counts[m][(len(picked),v)]+=1
    out={}
    for m,hist in counts.items():
        out[m]={'fwer':str(Q(sum(c for (r,v),c in hist.items() if v>0),n)),
                'fdr':str(sum(Q(c*v,n*max(r,1)) for (r,v),c in hist.items()))}
    return {'worlds':n,'methods':out}

def run():
    ranks=range(1,17)
    return {'null_iid':run_worlds(product(ranks,repeat=4),set(range(4))),
            'null_shared':run_worlds(((x,)*4 for x in ranks),set(range(4))),
            'mixed':run_worlds(((1,1,x,y) for x,y in product(ranks,repeat=2)),{2,3}),
            'step_trace':{m:reject((1,3,3,13),m) for m in METHODS}}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
