from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

ARMS=list(product(range(2),repeat=2))
CELLS=list(product(range(2),repeat=2))

def mean(v):
    return Q(sum(v),len(v))

def expand(m,rr,cc):
    return [m[i][j] for i in rr for j in cc]

def stats(xs):
    center=mean(xs)
    return {'mean':str(center),'variance':str(mean([(x-center)**2 for x in xs])),
            'support':[str(x) for x in sorted(set(xs))],'worlds':len(xs)}

def models(m):
    return {'crossed':stats([mean(expand(m,r,c)) for r,c in product(ARMS,repeat=2)]),
            'row_only':stats([mean(expand(m,r,(0,1))) for r in ARMS]),
            'col_only':stats([mean(expand(m,(0,1),c)) for c in ARMS]),
            'cells_naive':stats([mean([m[i][j] for i,j in s]) for s in product(CELLS,repeat=4)])}

def run():
    sparse=((0,None),(None,6))
    gaps=Counter(sum(x is None for x in expand(sparse,r,c)) for r,c in product(ARMS,repeat=2))
    return {'additive':models(((0,2),(4,6))),
            'interaction':models(((0,4),(4,0))),
            'sparse':{'missing_per_world':{str(k):v for k,v in gaps.items()},
                      'full_target_bounds':['3/2','9/2']}}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
