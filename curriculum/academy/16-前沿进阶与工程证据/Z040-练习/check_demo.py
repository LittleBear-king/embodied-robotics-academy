import argparse
from collections import defaultdict
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('report',type=Path)
    d=json.loads(parser.parse_args().report.read_text(encoding='utf-8'))
    require(set(d)==set('model normal force windows observations energy roll gridn gridf gridt grido'.split())
            and d['model']=='paper-capstone-v1','schema')
    expected=[['0','0','6','6',None],['0','0','6','12',None],['1/4','-3','0','0',None],
              ['0','-2','2','4',None],['0','-2','0','0',None],None,None]
    require(d['normal']==expected,'hand projection')
    require(d['force']==[[False,True,True],[False,False,True],[False]*3,[False,True,True],
                         [True]*3,[False]*3,None],'hand circular counterexamples')
    rows=[['low','0',None],['high','1',None],['high','2','3'],['mixed','0',None],['apart','0',None],
          ['unknown','0',None],['high','1',None],['high','1',None],['high','2','10']]
    require(d['windows']==rows,'hand window status')
    states=[[0,4,0],[1,2,1],[2,0,2]]
    require(d['observations']==[[states,[None,None,None]],[states[1:],[1,None,1]],
                                [states[1:2],[1,1,1]],None],'hand load hypotheses')
    require(d['energy']==[['1','-2','4'],['1/2','-1','1']] and
            d['roll']==[[0,6],[-6,0],[0,10]],'energy and point identity cards')
    ngrid=list(product(range(4),range(1,4),range(-5,4),(F(1,4),F(1,2),F(1))))
    require(len(d['gridn'])==len(ngrid),'normal grid coverage')
    for (g,m,u,h),cell in zip(ngrid,d['gridn']):
        gap,v,j,avg=map(F,cell[:4])
        require(len(cell)==5 and cell[4] is None and gap==g+h*v and j==m*(v-u) and avg*h==j and
                min(gap,j)>=0 and gap*j==0,'independent complementary projection')
    fgrid=[]
    for x,y,n in product(range(-5,6),range(-5,6),range(8)):
        inn=all(2*(i*x+j*y)<=n for i,j in product((-1,1),repeat=2))
        circ=4*(x*x+y*y)<=n*n
        ext=-n<=2*x<=n and -n<=2*y<=n
        require((not inn or circ) and (not circ or ext),'inclusion')
        fgrid.append([inn,circ,ext])
    require(d['gridf']==fgrid,'independent force inequalities')
    tgrid=[]
    for labels in product(('high','low','mixed','unknown','apart'),repeat=3):
        for a,b,c in product((1,2,4),repeat=3):
            for g in (0,1):
                starts=[0,a+g,a+b+g]
                ends=[a,a+b+g,a+b+c+g]
                trace=[]
                for i,t in enumerate(labels):
                    run=0
                    if t=='high':
                        j=i
                        while j and labels[j-1]=='high' and starts[j]==ends[j-1]:
                            j-=1
                        run=ends[i]-starts[j]
                    trace.append([t,str(F(run,2)),str(F(ends[i],2)) if run>=4 else None])
                tgrid.append(trace)
    require(d['gridt']==tgrid,'independent reverse suffix timing')
    observations=defaultdict(list)
    for l,c,r in product(range(5),repeat=3):
        observations[(l+c+r,2*l-2*r)].append([l,c,r])
    ogrid=[]
    for f,m,band in product(range(13),range(-8,9),(None,(0,2),(2,2),(5,5))):
        keep=[z for z in observations[(f,m)] if band is None or band[0]<=z[1]<=band[1]]
        signs=[{z[i]>0 for z in keep} for i in range(3)]
        ogrid.append([keep,[1 if s=={True} else 0 if s=={False} else None for s in signs]] if keep else None)
    require(d['grido']==ogrid,'independent forward wrench table')
    print(f'Z040 PASS: fixed capstone cards plus {len(ngrid)} normal, {len(fgrid)} friction, '
          f'{len(tgrid)} time, {len(ogrid)} load queries')


if __name__=='__main__':
    main()
