from argparse import ArgumentParser
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

def fraction(n,d):
    return str(Q(n,d)) if d else None

def summarize(states):
    e=sum(s!='X' for s in states)
    a=sum(s in 'SFM' for s in states)
    o=sum(s in 'SF' for s in states)
    good=states.count('S')
    m=a-o
    n=e-a
    return {'inventory':[len(states),e,a,o,good,states.count('F'),m,n],
            'observed':fraction(good,o),'launched_bounds':[fraction(v,a) for v in (good,good+m)],
            'fixed_eligible_task_bounds':[fraction(v,e) for v in (good,good+m)],
            'potential_if_started_bounds':[fraction(v,e) for v in (good,good+m+n)]}

def run():
    root=('FS','S','FF','S')
    fixture=summarize('SSSSFFMMNNXX')
    grid=[summarize(''.join(g)) for g in product('SFMN',repeat=3)]
    assert_free={
        'no_attempt':sum(x['inventory'][2]==0 for x in grid),
        'no_observed':sum(x['observed'] is None for x in grid),
        'any_success':sum(x['inventory'][4]>0 for x in grid),
        'potential_width_le_one_third':sum(Q(x['potential_if_started_bounds'][1])
             -Q(x['potential_if_started_bounds'][0])<=Q(1,3) for x in grid)}
    strata=[((90,100),(5,10)),((19,20),(6,10))]
    comparison={key:[str(out) for out in values] for key,values in {
        'pooled':[Q(e[0]+h[0],e[1]+h[1]) for e,h in strata],
        'balanced':[(Q(*e)+Q(*h))/2 for e,h in strata]}.items()}
    return {'fixture':fixture,
            'retry':[fraction(sum(x[0]=='S' for x in root),len(root)),
                     fraction(sum('S' in x for x in root),len(root)),
                     fraction(sum(x.count('S') for x in root),sum(map(len,root)))],
            'composition':comparison,'grid_size':len(grid),'grid':assert_free}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
