import argparse
from fractions import Fraction as F
from itertools import combinations,product
import json
from pathlib import Path

X=(-1,-1,1,1)
U=(-1,1,-1,1)


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def oracle(w,y):
    pairs=[(w[j]-w[i],y[j]-y[i]) for i,j in combinations(range(len(w)),2)]
    den=sum(dx*dx for dx,dy in pairs)
    if not den:
        mu=F(sum(y),len(y))
        return [None,None,str(mu),str(sum((v-mu)**2 for v in y))]
    k=F(sum(dx*dy for dx,dy in pairs),den)
    b=(sum(y)-k*sum(w))/len(w)
    # Sum of squared centered residuals from pair differences, divided by n.
    loss=sum((dy-k*dx)**2 for dx,dy in pairs)/len(w)
    return [str(k),str(b),None,str(loss)]


def main():
    p=argparse.ArgumentParser()
    p.add_argument('report',type=Path)
    d=json.loads(p.parse_args().report.read_text(encoding='utf-8'))
    require(set(d)==set('model fits repeat correction iv grid'.split())
            and d['model']=='paper-errors-in-variables-v1','schema')
    require(d['fits']==[['2','0',None,'0'],['1','0',None,'8'],['2','-6',None,'0'],
                         ['1','0',None,'0'],['4','0',None,'0'],['-2','0',None,'0'],
                         [None,None,'0','16']],'manual calibration and attenuation')
    require(d['repeat']==[['4/3','0',None,'32/3'],['1','0',None,'16']],
            'known orthogonal and shared variance')
    require(d['correction']==[['2','1'],['1','2'],['0',None],['-1',None]],
            'manual variance and invalid correction')
    require(d['iv']==[['8','4','2'],['8','8','1'],['8','0',None]],'moment certificates')
    grid=[]
    for scale,dep,ind,intrude,zero in product(range(4),range(-2,3),range(4),(-1,0,1),(-3,0,2)):
        w=[(scale+dep)*x+ind*u+zero for x,u in zip(X,U)]
        y=[2*scale*x+intrude*u for x,u in zip(X,U)]
        grid.append(oracle(w,y))
    require(d['grid']==grid,'independent pair differences')
    print(f'Z046 PASS: 7 regression, 2 repeated, 4 correction, 3 moment cards, {len(grid)} paired replays')


if __name__=='__main__':
    main()
