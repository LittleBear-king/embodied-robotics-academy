"""Synthetic position trajectories: reward ranking is not task certification."""
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class Episode:
    name: str
    source: str
    split: str
    position: tuple[int,...]

def evaluate(ep):
    p=ep.position
    if len(p)!=7 or p[0]!=0: raise ValueError('trajectory structure')
    if any(abs(y-x)>1 for x,y in zip(p,p[1:])): raise ValueError('nonlocal move')
    entries=sum(x!=2 and y==2 for x,y in zip(p,p[1:]))
    boundary=all(0<=x<=3 for x in p)
    success=boundary and p[-3:]==(2,2,2)
    return entries,boundary,success

def bench(rows):
    names,parents,out=set(),{},{}
    for row in rows:
        if row.name in names: raise ValueError('duplicate')
        names.add(row.name)
        if parents.setdefault(row.source,row.split)!=row.split: raise ValueError('leak')
        r,s,g=evaluate(row)
        out[row.name]=(r,s,g,2*int(g))
    return out

def main():
    a=Episode('hold','S1','train',(0,1,2,2,2,2,2))
    b=Episode('oscillate','S2','test',(0,1,2,1,2,1,2))
    c=Episode('boundary','S2','test',(0,-1,0,1,2,2,2))
    d=Episode('wait','S3','test',(0,0,0,0,0,0,0))
    rows=[a,b,c,d]
    out=bench(rows)
    assert out=={'hold':(1,True,True,2),'oscillate':(3,True,False,0),
                 'boundary':(1,False,False,0),'wait':(0,True,False,0)}
    assert max(out,key=lambda k:out[k][0])=='oscillate'
    assert max(out,key=lambda k:out[k][3])=='hold'
    for bad,why in [(rows+[a],'duplicate'),(rows+[replace(a,name='z',split='test')],'leak'),
                    ([replace(a,position=(0,2,2,2,2,2,2))],'nonlocal move')]:
        try: bench(bad)
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    print('entry winner oscillate: reward=3 success=false; gated winner hold: score=2 success=true; 3 controls passed')
if __name__=='__main__': main()
