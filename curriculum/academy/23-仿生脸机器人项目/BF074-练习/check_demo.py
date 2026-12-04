"""Independent gradient certificate and finite half-grid witness."""
from fractions import Fraction as F
import json,sys
from pathlib import Path

EX={'inside':(('1','1'),'0',('free','free')),
    'strong_upper':(('2','3/2'),'1/2',('upper_strong','free')),
    'weak_upper':(('2','1'),'0',('upper_weak','free')),
    'corner':(('2','3'),'26',('upper_strong','upper_strong')),
    'lower':(('-2','-3/2'),'1/2',('lower_strong','free')),
    'locked':(('0','5/2'),'9/2',('fixed','free'))}
TARGET={'inside':(2,1),'strong_upper':(4,1),'weak_upper':(3,1),'corner':(10,4),
        'lower':(-4,-1),'locked':(4,1)}
def req(ok,msg):
    if not ok: raise SystemExit(msg)
def main():
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    d=json.loads(p.read_text())
    req((d['lesson'],d['synthetic'],d['matrix'],d['residual'])==
        ('BF074',True,[[1,1],[0,1]],'prediction_minus_target'),'metadata')
    cases=d['cases']
    req(cases.keys()==EX.keys()|{'invalid'},'coverage')
    req(cases['invalid']==dict(target=[4,1],box=[3,2,-3,3],result='invalid_box',solution=None),'invalid')
    scans=0
    for name,(xy,j,m) in EX.items():
        rr=cases[name]
        req(rr['result']=='solved' and (tuple(rr['solution']),rr['sse'],tuple(rr['active']))==(xy,j,m),name)
        box=[0,0,-3,3] if name=='locked' else [-2,2,-3,3]
        req(rr['box']==box and rr['target']==list(TARGET[name]),name+' fixture')
        a,b,c,e=box
        u,v=TARGET[name]
        x,y=map(F,xy)
        r,s=x+y-u,y-v
        req(rr['residual']==list(map(str,(r,s))) and rr['gradient']==list(map(str,(r,r+s))),name+' arithmetic')
        for z,l,h,g in ((x,a,b,r),(y,c,e,r+s)):
            req(l<=z<=h,name+' feasibility')
            if l<h:
                req((z==l and g>=0) or (z==h and g<=0) or (l<z<h and g==0),name+' sign')
        naive=[min(b,max(a,u-v)),min(e,max(c,v))]
        req(rr['clipped']==list(map(str,naive)) and F(rr['clipped_sse'])==
            (naive[0]+naive[1]-u)**2+(naive[1]-v)**2,name+' clipping')
        for i in range(2*a,2*b+1):
            for k in range(2*c,2*e+1):
                f=F(i+k,2)-u; g=F(k,2)-v
                req(f*f+g*g>=F(j),name+' half grid')
                scans+=1
    req(scans==598 and cases['strong_upper']['clipped_sse']=='1','audit')
    print('BF074: 7 cases, six gradient certificates, 598 independent half-grid comparisons')
if __name__=='__main__':main()
