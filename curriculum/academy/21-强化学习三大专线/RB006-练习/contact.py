"""AABB ground/obstacle proxy comparisons in synthetic metres; no physics engine."""
from dataclasses import dataclass,replace
from fractions import Fraction as F

@dataclass(frozen=True)
class Box:
    name:str; lo:tuple; hi:tuple; group:int; accepts:int
    unit:str='m'; version:str='toy-v1'
def check(box):
    if box.unit!='m' or box.version!='toy-v1': raise ValueError('unit/version')
    if len(box.lo)!=3 or len(box.hi)!=3 or any(a>=b for a,b in zip(box.lo,box.hi)):
        raise ValueError('box')
def eligible(a,b):
    return bool(a.accepts&b.group and b.accepts&a.group)
def overlap(a,b):
    check(a);check(b)
    return eligible(a,b) and all(max(x,y)<=min(u,v) for x,y,u,v in zip(a.lo,b.lo,a.hi,b.hi))
def thickness(box):
    check(box);return box.hi[2]-box.lo[2]
def main():
    floor=Box('ground',(F(-1),F(-1),F(-1,10)),(F(1),F(1),F(0)),1,2)
    fine=Box('foot',(F(-1,20),F(-1,20),F(1,100)),(F(1,20),F(1,20),F(3,100)),2,1)
    broad=replace(fine,lo=(fine.lo[0],fine.lo[1],F(-1,100)))
    assert not overlap(floor,fine) and overlap(floor,broad)
    touch=replace(fine,lo=(fine.lo[0],fine.lo[1],F(0)))
    assert overlap(floor,touch) and not overlap(floor,replace(broad,accepts=0))
    assert thickness(fine)==F(1,50) and thickness(broad)==F(1,25)
    wall=Box('wall',(F(1,25),F(-1,10),F(0)),(F(1,5),F(1,10),F(3,20)),1,2)
    slim=replace(fine,hi=(F(3,100),fine.hi[1],fine.hi[2]))
    assert overlap(wall,fine) and not overlap(wall,slim)
    for bad,why in [(replace(fine,unit='mm'),'unit/version'),(replace(fine,hi=fine.lo),'box')]:
        try:overlap(floor,bad)
        except ValueError as e:assert str(e)==why
        else:raise AssertionError(why)
    print('toy-v1 m: foot gap 0.01; expanded overlap 0.01; filters suppress; wall witness; 2 rejects passed')
if __name__=='__main__':main()
