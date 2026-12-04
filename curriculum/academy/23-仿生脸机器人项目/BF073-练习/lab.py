"""Pure integer inverse-projection toy; never sends actuator commands."""
from argparse import ArgumentParser
from itertools import product
import json
from pathlib import Path

def score(x,y):
    return dict(axes=[x,y],projection=x+y,depth=x-y,effort=x*x+3*y*y)

def solve(target,bounds,depth=None):
    a,b,c,d=bounds
    candidates=[score(x,y) for x,y in product(range(a,b+1),range(c,d+1))
                if x+y==target and (depth is None or x-y==depth)]
    best=min((r['effort'] for r in candidates),default=None)
    opt=[r['axes'] for r in candidates if r['effort']==best]
    return dict(target=target,bounds=bounds,depth=depth,candidates=candidates,
                min_effort=best,minimizers=opt,chosen=opt[0] if opt else None,
                status='no_exact_candidate' if not opt else 'tied' if len(opt)>1 else 'unique_cost_choice')

def generate():
    b=(0,4,0,4)
    return dict(lesson='BF073',synthetic=True,projection='x+y',hidden='x-y',
                cost='x^2+3y^2',tie_break='lexicographic_only',
                cases={
                   'shared_projection':solve(4,b),
                   'secondary_view':solve(4,b,0),
                   'cost_tie':solve(2,b),
                   'bounded':solve(4,(0,2,0,4)),
                   'unreachable':solve(9,b),
                   'incompatible_view':solve(4,b,1),
                })

def main():
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path)
    d=p.parse_args().new_dir
    s=json.dumps(generate(),sort_keys=True,indent=2)+'\n'
    if d:
        d.mkdir()
        (d/'report.json').write_text(s,encoding='utf-8')
    else: print(s,end='')

if __name__=='__main__':main()
