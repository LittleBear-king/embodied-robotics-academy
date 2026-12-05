from fractions import Fraction as F
from pathlib import Path
from hashlib import sha256
import json

def seal(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()

def calibrate(card):
    K=F(card['K'])
    if K<=0: raise ValueError('positive quarter-turn length')
    sources=[]
    aa=ab=ya=yb=F(0)
    for src,l,r,s,t in card['samples']:
        if src in sources: raise ValueError('repeated source')
        sources.append(src)
        l,r,s,t=map(F,(l,r,s,t))
        aa+=l*l
        ab+=r*r
        ya+=l*(s-K*t/2)
        yb+=r*(s+K*t/2)
    if not aa or not ab: raise ValueError('unidentifiable data')
    x,y=ya/aa,yb/ab
    if min(x,y)<=0: raise ValueError('inadmissible radius')
    return {'kind':'mb040-exact-in-place-or-straight-v1','calibration':seal(card),
            'units':['paper_length','quarter_turn'],'K':str(K),'radius':[str(x),str(y)],
            'sources':sorted(sources),'axis_cap':'1/4','heading_cap':'0'}

def walk(script, frozen):
    K=F(frozen['K'])
    x=y=F(0)
    h=0
    L,R=map(F,frozen['radius'])
    for a,b in script:
        dl,dr=F(a)*L,F(b)*R
        s,t=(dl+dr)/2,(dr-dl)/K
        if (s and t) or t.denominator!=1:
            raise ValueError('outside exact route domain')
        dx,dy=((s,0),(0,s),(-s,0),(0,-s))[h%4]
        x,y,h=x+dx,y+dy,h+int(t)
        yield x,y,h

def blind(frozen,witness,book):
    if seal(frozen)!=witness: raise ValueError('freeze mismatch')
    known=set(frozen['sources'])
    observed=set()
    out={}
    for key,src,script,ref in book:
        if key in out or src in known or src in observed:
            raise ValueError('overlapping source or reused id')
        observed.add(src)
        result=list(walk(script,frozen))
        if len(result)!=len(ref) or not result: raise ValueError('reference horizon')
        errors=[(max(abs(x-F(u)),abs(y-F(v))),abs(k-F(a)))
                for (x,y,k),(u,v,a) in zip(result,ref)]
        mx,ma=(max(e[i] for e in errors) for i in (0,1))
        status='pass' if mx<=F(frozen['axis_cap']) and ma<=F(frozen['heading_cap']) else 'fail'
        out[key]=(status,str(mx),str(ma),tuple(map(str,result[-1])))
    return out

if __name__=='__main__':
    root=Path(__file__).parent
    f=calibrate(json.loads((root/'train.json').read_text()))
    w=seal(f)
    print(w,json.dumps(f,sort_keys=True))
    book=json.loads((root/'holdout.json').read_text())
    print(json.dumps(blind(f,w,book),sort_keys=True))
