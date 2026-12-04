from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json

cells=('cold-','cold+','hot-','hot+')

def fabricate(a=2,b=3,c=4,d=1):
    return [(f'{k}{r}',k,'V1',True,'P2',a+s*b+t*c+s*t*d+e)
            for t,s in product((-1,1),repeat=2)
            for k in [('cold' if t==-1 else 'hot')+('-' if s==-1 else '+')]
            for r,e in enumerate((-1,1))]

def evaluate(rows):
    xy={k:[] for k in cells}
    seen=set()
    for rid,k,ver,synced,task,val in rows:
        if rid in seen:
            return {'status':'duplicate'}
        seen.add(rid)
        if k not in xy or ver!='V1' or task!='P2':
            return {'status':'wrong_context'}
        if not synced:
            return {'status':'time_unbound'}
        xy[k].append(val)
    counts={k:len(vals) for k,vals in xy.items()}
    if set(counts.values())!={2}:
        return {'status':'unbalanced','counts':counts}
    means={k:F(sum(vals),2) for k,vals in xy.items()}
    c0,c1,h0,h1=(means[k] for k in cells)
    return {'status':'balanced_paper_only','counts':counts,
            'means':{k:str(v) for k,v in means.items()},
            'within_cell_range':{k:max(v)-min(v) for k,v in xy.items()},
            'thermal_at_minus':str(h0-c0),'thermal_at_plus':str(h1-c1),
            'branch_gap_cold':str(c1-c0),'branch_gap_hot':str(h1-h0),
            'thermal_marginal':str(F(h0+h1-c0-c1,2)),
            'branch_marginal':str(F(c1+h1-c0-h0,2)),
            'interaction_diff_of_diffs':str((h1-h0)-(c1-c0))}

base=fabricate()
def edit(row,idx,new):
    a=list(row); a[idx]=new
    return tuple(a)

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    named={'interaction':base,'reverse_order':base[::-1],
           'no_interaction':fabricate(d=0),'thermal_only':fabricate(b=0,d=0),
           'direction_only':fabricate(c=0,d=0),'flat':fabricate(b=0,c=0,d=0),
           'missing_hot_plus':base[:-2],'two_diagonals':base[:2]+base[-2:],
           'extra_repeat':base+[edit(base[0],0,'extra')],
           'wrong_version':[edit(base[0],2,'V0')]+base[1:],
           'wrong_task':[edit(base[0],4,'P1')]+base[1:],
           'no_alignment':[edit(base[0],3,False)]+base[1:],
           'repeat_identity':base+base[:1]}
    grid={f'{b},{c},{d}':evaluate(fabricate(b=b,c=c,d=d))
          for b,c,d in product((-2,0,2),repeat=3)}
    report={'scope':'synthetic-balanced-factorial','cards':{k:evaluate(v) for k,v in named.items()},'grid':grid}
    (d/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8')
