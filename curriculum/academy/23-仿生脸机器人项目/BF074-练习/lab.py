"""Exact 2-variable box least squares for synthetic fixtures only."""
from argparse import ArgumentParser
from fractions import Fraction as F
import json
from pathlib import Path

BOX=(-2,2,-3,3)
CASES={'inside':(2,1,BOX),'strong_upper':(4,1,BOX),'weak_upper':(3,1,BOX),
       'corner':(10,4,BOX),'lower':(-4,-1,BOX),'locked':(4,1,(0,0,-3,3)),
       'invalid':(4,1,(3,2,-3,3))}

def clip(x,lo,hi): return max(lo,min(hi,x))
def trace(x,y,u,v):
    r=x+y-u
    s=y-v
    return r,s,r*r+s*s

def status(z,l,h,g):
    if l==h: return 'fixed'
    if z==l: return 'lower_strong' if g>0 else 'lower_weak'
    if z==h: return 'upper_strong' if g<0 else 'upper_weak'
    return 'free'

def solve(u,v,box):
    a,b,c,d=box
    base=dict(target=[u,v],box=list(box))
    if a>b or c>d: return dict(base,result='invalid_box',solution=None)
    x0,y0=F(u-v),F(v)
    options={(F(x),clip(F(u+v-x,2),c,d)) for x in (a,b)}
    options|={(clip(F(u-y),a,b),F(y)) for y in (c,d)}
    if a<=x0<=b and c<=y0<=d: options.add((x0,y0))
    x,y=min(options,key=lambda p:trace(*p,u,v)[2])
    r,s,j=trace(x,y,u,v)
    g,h=r,r+s  # Gradient of half squared residual.
    naive=clip(x0,a,b),clip(y0,c,d)
    return dict(base,result='solved',solution=list(map(str,(x,y))),
                residual=list(map(str,(r,s))),sse=str(j),gradient=list(map(str,(g,h))),
                active=[status(x,a,b,g),status(y,c,d,h)],
                clipped=list(map(str,naive)),clipped_sse=str(trace(*naive,u,v)[2]))

def main():
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path)
    d=p.parse_args().new_dir
    report=dict(lesson='BF074',synthetic=True,matrix=[[1,1],[0,1]],
                residual='prediction_minus_target',cases={n:solve(*p) for n,p in CASES.items()})
    s=json.dumps(report,sort_keys=True,indent=2)+'\n'
    if d:
        d.mkdir()
        (d/'report.json').write_text(s,encoding='utf-8')
    else:print(s,end='')
if __name__=='__main__':main()
