from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json

def variance(j,m,a=2,b=3):
    return F(a*a,j)+F(b*b,j*m)

def enumerate_paper(j,m,a=2,b=3):
    scores=Counter()
    for seq in product((-1,1),repeat=j+j*m):
        value=F(a*sum(seq[:j]),j)+F(b*sum(seq[j:]),j*m)
        scores[value]+=1
    n=sum(scores.values())
    mu=sum(k*v for k,v in scores.items())/n
    var=sum((k-mu)**2*v for k,v in scores.items())/n
    tail=sum(v for k,v in scores.items() if abs(k)>=2)
    return {'assignments':n,'support_points':len(scores),'mean':str(mu),
            'variance':str(var),'tail_at_least_two':str(F(tail,n))}

def budget(total,a,b):
    candidates=[]
    for j in range(1,total+1):
        for m in range(1,total+1):
            cost=j*(4+m)
            if cost<=total:
                candidates.append((variance(j,m,a,b),j,m,cost))
    if not candidates:
        return {'status':'infeasible'}
    smallest=min(x[0] for x in candidates)
    return {'status':'paper_minimum','variance':str(smallest),
            'plans':[list(x[1:]) for x in candidates if x[0]==smallest]}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    out=p.parse_args().new_dir
    out.mkdir()
    cases={f'{j},{m}':enumerate_paper(j,m) for j,m in ((2,3),(3,2),(6,1))}
    budget_grid={f'{total},{a},{b}':budget(total,a,b)
                 for total,a,b in product((4,12,24),(0,2),(1,3))}
    report={'scope':'synthetic-independent-blocks',
            'errors':cases,'budget':budget_grid,
            'shared_block_errors':{'j':2,'m':3,'correct_variance':str(variance(2,3)),
                                   'as_if_independent_rows':str(F(13,6)),
                                   'all_repeats_reused':str(F(13,2))}}
    (out/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8')
