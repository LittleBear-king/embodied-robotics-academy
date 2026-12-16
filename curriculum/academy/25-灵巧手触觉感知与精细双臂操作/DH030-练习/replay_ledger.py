"""Deterministic paper-card replay only. No live clock or external inputs."""
from itertools import permutations, product
import json
import numpy as np

EXPECT={'A':(1,2,3),'B':(1,2)}

def canonical(rows):
    data={}
    for e,s,v in rows:
        if e not in EXPECT or s not in EXPECT[e] or type(v) is not int:
            raise ValueError('identity')
        k=e,s
        if k in data and data[k]!=v: raise ValueError('conflict')
        data[k]=v
    for e,seq in EXPECT.items():
        if any((e,k) not in data for k in seq): raise ValueError('missing')
    return [(e,k,data[(e,k)]) for e,seq in EXPECT.items() for k in seq]

def exact(rows):
    result=[]
    z=0
    for e,s,v in canonical(rows):
        if s==1: z=0
        z+=v
        result.append((e,s,z))
    return result

def numeric(rows):
    result=[]
    for e,seq in EXPECT.items():
        a=np.array(sorted(set((k,v) for p,k,v in rows if p==e)),dtype=np.int64)
        if tuple(a[:,0])!=seq: raise ValueError('identity or conflict')
        result.extend((e,k,int(v)) for k,v in zip(seq,np.cumsum(a[:,1]),strict=True))
    return result

def check(ok,msg):
    if not ok: raise RuntimeError(msg)

def rejected(rows,msg):
    try:
        canonical(rows)
    except ValueError as err:
        check(str(err)==msg,'wrong reason')
    else:
        raise RuntimeError('unexpected acceptance')

def main():
    keys=[(e,s) for e,seq in EXPECT.items() for s in seq]
    base=[('A',1,2),('A',2,-1),('A',3,2),('B',1,3),('B',2,-2)]
    n=0
    for values in product((-1,0,1),repeat=len(keys)):
        rows=tuple((*k,v) for k,v in zip(keys,values,strict=True))
        check(exact(rows)==numeric(rows),'epoch prefix trace')
        n+=1
    for perm in permutations(base):
        check(exact(perm)==numeric(perm)==exact(base),'arrival order')
    check(exact(base+[base[0]])==exact(base),'idempotent repeat')
    rejected(base+[('A',1,9)],'conflict')
    rejected(base[1:],'missing')
    rejected(base+[('Z',1,0)],'identity')
    check(exact(base)[3]==('B',1,3),'epoch reset')
    check([r[2] for r in exact(base)]==[2,1,3,3,1],'independent witness')
    print(json.dumps({'value_profiles':n,'permutations':120,'controls':6,
                      'trace':[r[2] for r in exact(base)]},sort_keys=True))

if __name__=='__main__': main()
