"""Fictional paper dial only: distinguish clipped, missing and invalid rows."""
from itertools import product
import json
import numpy as np

LIMIT=3
MAX=6
TOKENS=(None,0,1,2,3)

def band(y):
    if y is None: return 0,MAX
    if not 0<=y<=LIMIT: raise ValueError('paper code invalid')
    return (LIMIT,MAX) if y==LIMIT else (y,y)

def total(rows):
    bounds=tuple(map(band,rows))
    return sum(x for x,_ in bounds),sum(y for _,y in bounds)

def numeric(rows):
    values=np.array(tuple(product(range(MAX+1),repeat=len(rows))))
    code=np.minimum(values,LIMIT)
    keep=np.ones(len(values),dtype=bool)
    for j,y in enumerate(rows):
        if y is not None: keep &= (code[:,j]==y)
    return tuple(map(int,(values[keep].sum(axis=1).min(),values[keep].sum(axis=1).max())))

def check(ok,msg):
    if not ok: raise RuntimeError(msg)

def main():
    count=0
    for n in (1,2,3):
        for obs in product(TOKENS,repeat=n):
            check(total(obs)==numeric(obs),'preimage image')
            count+=1
    check(total((3,))==(3,6),'clipped')
    check(total((None,))==(0,6),'missing')
    check(total((3,2))==(5,8),'additive evidence')
    check(total((3,3))[1]>sum((3,3)),'score sum understates target')
    check(total((3,0))[0]<total((2,2))[0]<total((3,0))[1],
          'rank reversal')
    try:
        total((4,))
    except ValueError:
        pass
    else:
        raise RuntimeError('out-of-domain')
    print(json.dumps({'profiles':count,'controls':6,'clipped_band':list(total((3,)))},sort_keys=True))

if __name__=='__main__': main()
