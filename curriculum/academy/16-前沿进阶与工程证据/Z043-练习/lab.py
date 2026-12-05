import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

EPS=(F(0),F(1,10**4),F(1,10),F(1),F(2))
ETA=(F(-1,20),F(0),F(1,20))


def extra(e,x,y,add):
    return 4*((x+y)**2+(e*y)**2)+(x-y)**2*int(add)


def profile(e,t):
    y=-t/(1+e*e)
    return list(map(str,(extra(e,0,t,False),extra(e,-t,t,False),y,extra(e,t,y,False))))


def respond(e,h):
    if not e:
        return [None,'3',str(4+4*h*h)]
    d=h/e
    return [[str(1-d),str(2+d)],str(-1-2*d),'4']


def main():
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    out=p.parse_args().out
    e=F(1,10)
    data=dict(model='paper-valley-v1',
              base=['4',str(extra(e,1,-1,False)),str(extra(e,1,1,False)),'-1','1'],
              added=[str(extra(e,1,-1,True)),str(extra(e,1,1,True))],
              rank=[[2 if z else 1,str(16*z*z)] for z in EPS],
              cost=[str(extra(z,x,y,h)) for z,x,y,h in product(EPS,range(-4,5),range(-4,5),(False,True))],
              profile=[profile(z,t) for z,t in product(EPS,range(-4,5))],
              response=[respond(z,n) for z,n in product(EPS,ETA)])
    out.mkdir()
    (out/'report.json').write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
