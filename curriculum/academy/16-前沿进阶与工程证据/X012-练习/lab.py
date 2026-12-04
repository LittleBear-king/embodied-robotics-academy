from argparse import ArgumentParser
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

T = (0,1,4,6)
V = (2,8,2,4)

def areas(t, v, window, missing=()):
    left_total = linear_total = uncovered = Q(0)
    for i,a in enumerate(t[:-1]):
        b = t[i+1]
        l,r = max(a,window[0]), min(b,window[1])
        if l >= r:
            continue
        if i in missing:
            uncovered += r-l
            continue
        left_total += v[i]*(r-l)
        slope = Q(v[i+1]-v[i],b-a)
        x,y = v[i]+slope*(l-a),v[i]+slope*(r-a)
        linear_total += (x+y)*(r-l)/2
    return Q(left_total),Q(linear_total),Q(uncovered)

def exact(seq):
    return [str(x) for x in seq]

def run():
    zi, ti, _ = areas(T,V,(0,6))
    clip = areas(T,V,(Q(1,2),5))
    keep,_,missing = areas(T,V,(0,6),missing=(1,))
    grid = [areas(T,(*row,4),(0,6))[:2] for row in product((0,2,8),repeat=3)]
    return {'rows_average':str(Q(sum(V[:-1]),3)),
            'whole_J':exact((zi,ti)),
            'whole_avg_W':exact((zi/6,ti/6)),
            'clip_J':exact(clip[:2]),
            'unknown_duration_s':str(missing),
            'bounded_J':exact((keep,keep+10*missing)),
            'wrong_arrival_zoh_J':str(areas((0,2,4,6),V,(0,6))[0]),
            'grid':{'size':len(grid),'equal':sum(x==y for x,y in grid),
                    'summed_J':exact(tuple(sum(column) for column in zip(*grid)))}}

if __name__ == '__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
