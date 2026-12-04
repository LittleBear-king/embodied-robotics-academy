from argparse import ArgumentParser
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

def integrate(rate, dt, gamma=Q(1)):
    return sum((v*dt*gamma**i for i,v in enumerate(rate)),Q(0))

def dump(items):
    return [str(v) for v in items]

def run():
    coarse = (4,0,2)
    fine = tuple(x for x in coarse for _ in range(2))
    a,b = Q(1,2),Q(1,4)
    c,d = Q(1,4),Q(1,2)
    grid = list(product((-2,0,3),repeat=3))
    sums = [integrate(row,a) for row in grid]
    fine_sums = [integrate(tuple(x for x in row for _ in range(2)),b) for row in grid]
    events = [(0,2),(4,1)]
    return {'plain_J':dump([integrate(coarse,a),integrate(fine,b)]),
            'raw_wrong_W':dump([sum(coarse),sum(fine)]),
            'left_J':dump([integrate(coarse,a,c),integrate(fine,b,d)]),
            'zoh_normalized_J':dump([integrate(coarse,a,c)*Q(3,4)/a,
                                      integrate(fine,b,d)*Q(1,2)/b]),
            'events_J':dump([sum(amount*g**(i//stride) for i,amount in events)
                             for g,stride in ((c,2),(d,1))]),
            'grid':{'size':len(grid),'same':sum(x==y for x,y in zip(sums,fine_sums)),
                    'sum_J':str(sum(sums)),'min_J':str(min(sums)),'max_J':str(max(sums))}}

if __name__ == '__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    out=p.parse_args().new_dir
    out.mkdir()
    (out/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
