"""Offline exact discounting comparisons, independent of task success."""
from dataclasses import dataclass,replace
from fractions import Fraction as F

@dataclass(frozen=True)
class Path:
    name:str
    group:str
    split:str
    rewards:tuple[int,...]
    success:bool

def discounted(rewards,gamma):
    g=F(gamma)
    if not 0<=g<=1: raise ValueError('gamma')
    out=F(0)
    for reward in reversed(rewards): out=F(reward)+g*out
    return out

def compare(rows,gamma):
    groups, names={}, set()
    if not rows or len({len(x.rewards) for x in rows})!=1:
        raise ValueError('unequal horizon')
    result={}
    for row in rows:
        if row.name in names: raise ValueError('duplicate')
        names.add(row.name)
        if groups.setdefault(row.group,row.split)!=row.split: raise ValueError('leak')
        result[row.name]=(discounted(row.rewards,gamma),row.success)
    return result

def main():
    a=Path('now','a','train',(2,0,0,0),False)
    b=Path('later','b','test',(0,0,0,5),True)
    rows=[a,b]
    assert compare(rows,F(1,2))=={'now':(2,False),'later':(F(5,8),True)}
    assert compare(rows,F(4,5))=={'now':(2,False),'later':(F(64,25),True)}
    assert compare(rows,0)['later'][0]==0 and compare(rows,1)['later'][0]==5
    assert discounted((2,-3),F(1,2))==F(1,2)
    assert discounted((0,0,0,5), F(16,25))==discounted((0,0,0,0,0,0,5),F(4,5))
    for f,why in [(lambda:compare(rows,F(101,100)),'gamma'),
                  (lambda:compare([a,replace(b,group='a')],F(1,2)),'leak'),
                  (lambda:compare([a,replace(b,rewards=(5,))],F(1,2)),'unequal horizon')]:
        try: f()
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    print('gamma=1/2 chooses now (2>5/8); gamma=4/5 chooses later (64/25>2); physical-rate witness and 3 rejects passed')
if __name__=='__main__': main()
