from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json

def solve(rows):
    # Each row is a paper witness to a*alpha+b*beta=y.
    if len({r[0] for r in rows})!=len(rows):
        return {'status':'duplicate'}
    if any(r[1]!='Z24' for r in rows):
        return {'status':'wrong_context'}
    table=[list(map(F,r[2:])) for r in rows]
    pivots=[]
    rank=0
    for j in range(2):
        idx=next((i for i in range(rank,len(table)) if table[i][j]),None)
        if idx is None:
            continue
        table[rank],table[idx]=table[idx],table[rank]
        row=table[rank]
        table[rank]=[z/row[j] for z in row]
        for i,a in enumerate(table):
            if i!=rank:
                table[i]=[b-a[j]*c for b,c in zip(a,table[rank])]
        pivots.append(j)
        rank+=1
    if any(a==b==0 and y for a,b,y in table):
        return {'status':'inconsistent','rank':rank}
    if rank==2:
        return {'status':'unique','rank':2,'solution':[str(table[i][-1]) for i in range(2)]}
    if rank==0:
        return {'status':'unidentified','rank':0}
    idx=pivots[0]
    row=table[0]
    null=[F(0),F(0)]
    null[1-idx]=1
    null[idx]=-row[1-idx]
    return {'status':'family','rank':1,'equation':list(map(str,row)),'null_direction':list(map(str,null))}

def record(i,a,b,y,z='Z24'):
    return (i,z,a,b,y)
only=[record('pose-0',1,1,5),record('pose-1',1,1,5),record('pose-2',1,1,5)]

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    named={'three_poses':only,'scaled_same':[*only,record('redundancy',2,2,10)],
           'independent_alpha':[*only,record('index-proof',1,0,2)],
           'independent_beta':[*only,record('datum-proof',0,1,3)],
           'equivalent_anchor':[*only,record('distinct-fixture-proof',1,-1,-1)],
           'contradiction_rank1':[*only,record('other-episode',1,1,6)],
           'contradiction_rank2':[*only,record('index-proof',1,0,2),record('datum-proof',0,1,4)],
           'wrong_context':[*only,record('index-proof',1,0,2,'Z23')],
           'duplicated':[*only,only[0]],'empty':[],'only_beta':[record('datum-proof',0,1,3)]}
    grid={f'{a},{b},{k}':solve([record('p',1,1,a+b),record('anchor',k,0,k*a)])
          for a,b,k in product((-3,0,4),(-2,1,3),(-2,1,3))}
    fitted=solve(named['independent_alpha'])
    h=F(12)+sum(map(F,fitted['solution']))
    report={'scope':'paper-only','raw_named':named,'cases':{k:solve(v) for k,v in named.items()},
            'grid':grid,'holdout':{'raw_equivalent_angle':12,'predicted':str(h)}}
    (d/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8')
