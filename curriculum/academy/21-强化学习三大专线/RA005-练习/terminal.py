"""Offline finite-horizon target semantics, exact synthetic arithmetic."""
from dataclasses import dataclass,replace
from fractions import Fraction as F
from enum import Enum

class End(Enum):
    STEP='step'
    SUCCESS='success'
    FAILURE='failure'
    DEADLINE='deadline'
    RECORDER='recorder'

@dataclass(frozen=True)
class Record:
    reason:End
    reward:int
    continuation:int|None
    next_state:str|None
    remaining:int

def target(row,gamma=F(1,2)):
    if not isinstance(row.reason,End): raise ValueError('reason')
    if not 0<=gamma<=1: raise ValueError('gamma')
    terminal=row.reason in (End.SUCCESS,End.FAILURE,End.DEADLINE)
    if row.remaining<0 or (row.reason==End.DEADLINE and row.remaining!=0):
        raise ValueError('deadline evidence')
    if terminal: return F(row.reward)
    if row.remaining==0: raise ValueError('deadline evidence')
    if row.next_state is None or row.continuation is None:
        raise ValueError('continuation unavailable')
    return F(row.reward)+gamma*row.continuation

def main():
    rec=Record(End.RECORDER,1,6,'pose_A',2)
    cases=[rec,replace(rec,reason=End.STEP),replace(rec,reason=End.SUCCESS),
           replace(rec,reason=End.FAILURE,reward=-2),
           replace(rec,reason=End.DEADLINE,remaining=0)]
    assert [target(x) for x in cases]==[4,4,1,-2,1]
    assert [F(x.reward) for x in cases]==[1,1,1,-2,1]
    for r,why in [(replace(rec,next_state=None),'continuation unavailable'),
                  (replace(rec,continuation=None),'continuation unavailable'),
                  (replace(rec,remaining=0),'deadline evidence'),
                  (replace(rec,reason=End.DEADLINE),'deadline evidence'),
                  (replace(rec,reason='done'),'reason')]:
        try: target(r)
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    assert target(replace(rec,reason=End.FAILURE,reward=-2,continuation=None,next_state=None))==-2
    print('step/recorder=4; success/deadline=1; failure=-2; 5 rejects passed')
if __name__=='__main__': main()
