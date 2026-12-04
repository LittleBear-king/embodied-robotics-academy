from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from itertools import combinations_with_replacement, product
import json
from pathlib import Path

def judge(g,a):
    if g[0]>g[1] or a[0]>a[1]:
        return 'invalid'
    if a[0]>10:
        return 'guard_exceeded'
    if g[1]<=5:
        return 'gain_not_above'
    if g[0]>5 and a[1]<=10:
        return 'both_supported'
    return 'unresolved'

def change(old,new):
    return list(map(str,(new-old,(new-old)/old,(new-old)/(1-old))))

def run():
    cases={'both':((6,9),(2,9)),'touch_gain':((5,8),(2,9)),
           'guard_bad':((8,10),(11,14)),'guard_unknown':((8,10),(9,12)),
           'tiny':((1,4),(2,3)),'touch_guard':((6,8),(8,10)),
           'invalid':((9,6),(2,3)),'gain_unknown':((4,6),(9,11))}
    grid_a=list(combinations_with_replacement((4,5,6),2))
    grid_b=list(combinations_with_replacement((9,10,11),2))
    grid=Counter(judge(x,y) for x,y in product(grid_a,grid_b))
    return {'reports':{k:judge(*v) for k,v in cases.items()},'grid':dict(grid),
            'ratio_examples':[change(Q(1,5),Q(1,4)),change(Q(4,5),Q(17,20))]}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
