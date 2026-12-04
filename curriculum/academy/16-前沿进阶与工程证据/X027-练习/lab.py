from argparse import ArgumentParser
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

def check(row,p):
    k=sum(row)
    raw=abs(Q(k,3)-p)<=Q(1,4)
    cells=[product_weight(bits,p) for bits in product((0,1),repeat=3) if sum(bits)<=k]
    other=[product_weight(bits,p) for bits in product((0,1),repeat=3) if sum(bits)>=k]
    l,r=sum(cells),sum(other)
    return raw,l>=Q(1,8) and r>=Q(1,8),l>Q(1,8) and r>Q(1,8)

def product_weight(bits,p):
    w=Q(1)
    for b in bits:
        w*=p if b else 1-p
    return w

def run_case(p,mode):
    worlds=[(bits,product_weight(bits,p)) for bits in product((0,1),repeat=3)] if mode=='iid' else [((0,)*3,1-p),((1,)*3,p)]
    out=[Q(),Q(),Q()]
    witness={}
    for bits,prob in worlds:
        mask=check(bits,p)
        for i,v in enumerate(mask):
            if v:
                out[i]+=prob
        witness[str(sum(bits))]=[int(x) for x in mask]
    return {'coverage':list(map(str,out)),'acceptance':witness}

def run():
    pts=[Q(x,8) for x in range(9)]
    return {'order':['fixed_radius','closed_binomial_tails','open_binomial_tails'],
            'iid_coverage':{str(p):run_case(p,'iid')['coverage'] for p in pts},
            'check_half':run_case(Q(1,2),'iid')['acceptance'],
            'shared_coverage':{str(p):run_case(p,'shared')['coverage'] for p in (Q(3,8),Q(1,2))}}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
