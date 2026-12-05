import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

IDS=('paper-static','paper-periodic','paper-incomplete')
XPER=(1,-1)*4


def assess(x,y,k,threshold):
    delta=[F(v)-k*u for u,v in zip(x,y) if v is not None]
    seen=len(delta)
    total=len(x)
    sse=sum(v*v for v in delta)
    mx=max(map(abs,delta),default=None)
    status='unknown' if seen<total else 'pass' if mx<=threshold else 'fail'
    mse=F(sse,total) if seen==total else None
    return dict(target=total,seen=seen,sse=str(sse),maximum=None if mx is None else str(mx),
                full_mse=None if mse is None else str(mse),status=status)


def guard(version,k,train):
    if set(train)&set(IDS):
        return 'role_overlap'
    if version!='frozen-v1' or k!=2:
        return 'model_changed'
    return 'allowed'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    out=p.parse_args().out
    train=[[1,2],[2,4]]
    k=F(sum(x*y for x,y in train),sum(x*x for x,y in train))
    lo=max(F(9,5),F(19,5)/2)
    hi=min(F(11,5),F(21,5)/2)
    pairs=[((1,2,1,2),(2,4,2,4)),(XPER,tuple(3*x for x in XPER)),
           ((1,2,1,2),(2,None,2,4))]
    cases=[assess(x,y,k,F(1,4)) for x,y in pairs]
    r=[y-k*x for x,y in zip(*pairs[1])]
    counting=[sum(v['status']==name for v in cases) for name in ('pass','fail','unknown')]
    guards=[guard('frozen-v1',2,['paper-train']),
            guard('frozen-v1',3,['paper-train']),
            guard('frozen-v2',2,['paper-train']),
            guard('frozen-v1',2,['paper-train',IDS[1]])]
    grid=[assess(x,[None if a==missing else 2*u+e for a,(u,e) in enumerate(zip(x,delta))],k,t)
          for x,delta,missing,t in product(((1,2,1,2),(-1,1,-1,1)),
                     product((F(-1,4),F(0),F(1,2)),repeat=4),(-1,0,2),(F(1,4),F(1,2)))]
    d=dict(model='paper-ident-report-v1',freeze=['frozen-v1','paper-train',str(k)],
           plan=list(IDS),band=[str(lo),str(hi)],
           band_witness=[str(2*(hi-2)),str(3-hi),str(3-lo)],
           cases=cases,counts=counting,nyquist=str(sum((-1)**i*v for i,v in enumerate(r))**2),
           guards=guards,scope='static_classroom_only',physical='not_tested',grid=grid)
    out.mkdir()
    (out/'report.json').write_text(json.dumps(d,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
