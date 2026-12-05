import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

COS=(1,0,-1,0)


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def oracle(r):
    n=len(r)
    # Sum pair products by cyclic difference, not FFT of the waveform.
    c=[0]*n
    for i,j in product(range(n),repeat=2):
        c[(j-i)%n]+=r[i]*r[j]
    power=[sum(c[j]*COS[(j*(k if n==4 else k//2))%4] for j in range(n))
           if n==4 or k%2==0 else 0 for k in range(n)]
    single=[v+(power[n-i] if 0<i<n//2 else 0) for i,v in enumerate(power[:n//2+1])]
    energy=sum(x*x for x in r)
    require(sum(power)==sum(single)==n*energy,'exact Parseval')
    return dict(kind='complete',power=power,one=single,acf=c,r=list(r),
                mean=str(F(sum(r),n)),sse=energy,mse=str(F(energy,n)))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('report',type=Path)
    d=json.loads(p.parse_args().report.read_text(encoding='utf-8'))
    require(set(d)==set('model train held cases demean cross grid'.split()) and
            d['model']=='paper-holdout-spectrum-v1','schema')
    require(d['train']==['paper-fit'] and
            d['held']==['paper-A','paper-B','paper-C','paper-C-removed-mean','paper-window-checks'],
            'frozen disjoint identities')
    aa=(1,-1)*4;bb=(1,1,-1,-1)*2
    c=[oracle(r) for r in (aa,bb,(1,)*8,(-1,1,1,-1)*2,(0,)*8,(1,0,-1,0))]
    c.extend([dict(kind='incomplete',power=None),dict(kind='unsupported',power=None)])
    require(d['cases']==c,'fixed circular and unavailable cards')
    require([v['power'] for v in c[:3]]==[[0,0,0,0,64,0,0,0],
                                          [0,0,32,0,0,0,32,0],[64,0,0,0,0,0,0,0]]
            and c[1]['power']==c[3]['power'] and c[1]['r']!=c[3]['r'],'hand spectrum and shift')
    require(d['demean']==['1',8],'explicit lost DC energy')
    require(d['cross']==[[8,-8]*4,[0]*8,[0,1,0,0]],'manual cross-correlation sign and relevance')
    grid=[oracle(r) for r in product(range(-2,3),repeat=4)]
    require(d['grid']==grid,'independent cyclic autocorrelation power')
    print(f'Z049 PASS: 8 fixed cards, 3 cross-correlation checks, {len(grid)} exact power replays')


if __name__=='__main__':
    main()
