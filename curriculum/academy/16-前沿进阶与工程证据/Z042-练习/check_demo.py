import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def oracle(x,y):
    lo,hi=min(x),max(x)
    if lo==hi:
        return None
    c=lo+sum(v-lo for v in x)/len(x)
    s=max(hi-c,c-lo)
    yc=F(sum(y),len(y))
    raw_k=sum((v-c)*(u-yc) for v,u in zip(x,y))/sum((v-c)**2 for v in x)
    raw_b=yc-c*raw_k
    pred=[str(raw_b+v*raw_k) for v in x]
    return dict(stat=list(map(str,(c,s))),z=[str((v-c)/s) for v in x],
                norm=list(map(str,(yc,s*raw_k))),raw=list(map(str,(raw_b,raw_k))),pred=pred)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('report',type=Path)
    d=json.loads(p.parse_args().report.read_text(encoding='utf-8'))
    require(set(d)==set('model training_ids base held holdout_error hypothetical_leak ridge degenerate grid'.split())
            and d['model']=='paper-training-scale-v1','schema')
    require(d['training_ids']==['paper-a','paper-b','paper-c'],'training membership')
    require(d['base']==dict(stat=['1002','2'],z=['-1','0','1'],
                            norm=['8/3','2'],raw=['-2998/3','1'],pred=['2/3','8/3','14/3']),
            'manual affine card')
    require(d['held']==[[['2','3'],['20/3','26/3']],[['-2','6'],['-4/3','44/3']]] and
            d['holdout_error']=='7/3','frozen holdout and unclipped range')
    require(d['hypothetical_leak']==['1003','3'],'counterfactual wrong fit population')
    require(d['ridge']==['8/9','2/3','8/9'],'physical penalty control')
    require(d['degenerate']==[None,None],'empty and constant')
    grid=[oracle(tuple(offset+factor*z for z in x),y)
          for x,y,offset,factor in product(product((-1,0,1),repeat=3),product((-1,0,1),repeat=3),
                                           (0,10**20),(F(1,10**10),F(7,2)))]
    require(d['grid']==grid,'extrema of centered support and independent raw affine fit')
    print(f'Z042 PASS: train/holdout, leakage & ridge controls, 2 degenerate inputs, {len(grid)} exact affine cases')


if __name__=='__main__':
    main()
