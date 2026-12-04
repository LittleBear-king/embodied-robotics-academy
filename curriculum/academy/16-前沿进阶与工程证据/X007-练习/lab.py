from argparse import ArgumentParser
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from pathlib import Path
import json

PLAN={'version':'paper-P1','primary':'success_delta', 'direction':'higher',
      'paired_ids':['A','B','C','D'], 'unknown':'interval_keep_denominator',
      'secondary':['latency_delta']}

def digest(plan):
    return sha256(json.dumps(plan,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def compare(plan,lock,issued,first,rows):
    if digest(plan)!=lock:
        return {'status':'plan_changed'}
    if issued>=first:
        return {'status':'timing_unproven'}
    if plan!=PLAN:
        return {'status':'different_scope'}
    if set(rows)!=set(plan['paired_ids']):
        return {'status':'denominator_mismatch'}
    lo=hi=0
    lat=0
    for k in plan['paired_ids']:
        a,b,l,r=rows[k]
        lo+=(0 if a is None else a)-(1 if b is None else b)
        hi+=(1 if a is None else a)-(0 if b is None else b)
        lat+=l-r
    n=len(plan['paired_ids'])
    return {'status':'locked_comparison','denominator':n,'primary_bounds':[str(F(lo,n)),str(F(hi,n))],
            'secondary_latency_delta':str(F(lat,n)), 'secondary_role':'descriptive_only'}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    rows={'A':(1,0,9,7),'B':(1,0,8,6),'C':(0,1,3,5),'D':(1,1,4,4)}
    unknown={**rows,'A':(None,0,9,7),'C':(0,None,3,5)}
    start=digest(PLAN)
    alt={**PLAN,'primary':'latency_delta','direction':'lower'}
    cases={'planned':compare(PLAN,start,1,2,rows),
           'unknown':compare(PLAN,start,1,2,unknown),
           'missing_pair':compare(PLAN,start,1,2,{k:v for k,v in rows.items() if k!='C'}),
           'metric_switch':compare(alt,start,1,2,rows),
           'self_locked_alternative':compare(alt,digest(alt),1,2,rows),
           'equal_clock':compare(PLAN,start,2,2,rows),
           'after_observation':compare(PLAN,start,3,2,rows)}
    # Fictional independent sign screens; no p-value or real experiment.
    exact={}
    for k in range(1,5):
        n=hits=0
        for signs in product((0,1),repeat=3*k):
            n+=1
            if any(sum(signs[j:j+3])==3 for j in range(0,3*k,3)):
                hits+=1
        exact[str(k)]={'sequences':n,'any_all_positive':str(F(hits,n))}
    report={'scope':'synthetic-lock-only','plan':PLAN,'plan_sha256':start,
            'cards':cases,'paper_sign_grid':exact}
    (d/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8')
