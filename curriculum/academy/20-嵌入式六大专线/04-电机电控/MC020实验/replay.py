"""Synthetic interval replay for a recorded teaching measurement chain."""
from dataclasses import dataclass
from fractions import Fraction as F
@dataclass(frozen=True)
class Sample:
    t:int
    code:int | None
    quality:str
    epoch:str
@dataclass(frozen=True)
class Model:
    step:F
    bias_bounds:tuple[F,F]
    slope_bounds:tuple[F,F]
    half_error:F
    max_code:int
def replay(samples, model, epoch):
    m=model
    a,b=map(F,m.bias_bounds)
    c,d=map(F,m.slope_bounds)
    step,err=map(F,(m.step,m.half_error))
    if not (0<c<=d and a<=b and step>0 and err>=0 and m.max_code>1 and epoch):
        raise ValueError("invalid synthetic mapping")
    out=[]
    last=None
    for x in samples:
        if last is not None and x.t<=last: raise ValueError('sample order')
        last=x.t
        if x.epoch!=epoch:
            out.append((x.t,'wrong-epoch',None))
        elif x.quality!='valid' or x.code is None:
            out.append((x.t,'unobserved',None))
        elif type(x.code) is not int or not 0<=x.code<=m.max_code:
            raise ValueError('invalid code')
        elif x.code in (0,m.max_code):
            out.append((x.t,'rail-censored',None))
        else:
            lo,hi=x.code*step-err-b,x.code*step+err-a
            v=[p/q for p in [lo,hi] for q in [c,d]]
            out.append((x.t,'estimated',(min(v),max(v))))
    return out
MODEL=Model(F(1,5),(F(9,10),F(11,10)),(F(1,5),F(1,4)),F(1,10),15)
if __name__=='__main__':
    print(replay([Sample(1,4,'valid','A'),Sample(2,None,'missing','A'),
                  Sample(3,6,'valid','A'),Sample(4,15,'valid','A')],MODEL,'A'))
