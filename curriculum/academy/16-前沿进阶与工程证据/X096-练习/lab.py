from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from json import dumps
from pathlib import Path

IDS='abcdefgh'
BASE=(0,0,1,1,0,0,1,1)
FORMS=(
 ('turnover','v1',(1,1,1,0,1,0,1,0)),
 ('quiet_same_margins','v1',(1,0,1,1,0,0,1,1)),
 ('partial','v1',(1,1,1,None,1,0,1,None)),
 ('no_observed','v1',(None,)*8),
 ('bool_wrong','v1',(1,True,1,0,1,0,1,0)),
 ('wrong_contract','v2',(1,1,1,0,1,0,1,0)),
)
def metrics(name,version,alt):
    out={'case':name,'status':None,'candidate':None,'transitions':None,
         'complete_case_delta':None,'planned_delta':None,'planned_improved':None,'planned_regressed':None}
    if version!='v1':
        out['status']='incomparable'
        return out
    if len(alt)!=len(BASE) or any(x is not None and (type(x) is not int or x not in (0,1)) for x in alt):
        out['status']='invalid'
        return out
    seen=Counter(str(a)+str(b) for a,b in zip(BASE,alt) if b is not None)
    known=sum(seen.values())
    improved=seen['01']; regressed=seen['10']
    u0=sum(a==0 and b is None for a,b in zip(BASE,alt))
    u1=sum(a==1 and b is None for a,b in zip(BASE,alt))
    d=improved-regressed
    out.update(status='descriptive', candidate=dict(zip(IDS,alt)),transitions=[seen[k] for k in ('00','01','10','11')],
               complete_case_delta=str(Q(d,known)) if known else None,
               planned_delta=[str(Q(d-u1,8)),str(Q(d+u0,8))],
               planned_improved=[improved,improved+u0],planned_regressed=[regressed,regressed+u1])
    return out

# Separate unpaired composition counterexample.
CELLS={'easy':((8,10),(1,1)),'hard':((0,1),(2,10))}
def composition():
    strata={k:[Q(*x) for x in pair] for k,pair in CELLS.items()}
    coarse=[Q(sum(pair[i][0] for pair in CELLS.values()),sum(pair[i][1] for pair in CELLS.values())) for i in range(2)]
    same_weight=sum(v[1]-v[0] for v in strata.values())/len(strata)
    return {'stratum_differences':{k:str(v[1]-v[0]) for k,v in strata.items()},
            'crude_marginals':list(map(str,coarse)),'crude_delta':str(coarse[1]-coarse[0]),
            'standardized_half_half':str(same_weight)}
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    a=p.parse_args()
    r={'base':dict(zip(IDS,BASE)), 'cases':[metrics(*x) for x in FORMS],'composition':composition()}
    a.new_dir.mkdir()
    (a.new_dir/'report.json').write_text(dumps(r,sort_keys=True,indent=2)+'\n',encoding='utf-8')
