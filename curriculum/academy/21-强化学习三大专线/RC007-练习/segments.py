"""Offline synthetic segmentation; a streaming result uses only its prefix."""
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class Row:
    run:str
    parent:str
    split:str
    tick:int
    start:bool=False
    reached:bool=False
    reset:bool=False

def segments(rows):
    parent_split, run_info, states, out = {}, {}, {}, []
    for r in rows:
        if parent_split.setdefault(r.parent,r.split)!=r.split:
            raise ValueError('parent split leak')
        if run_info.setdefault(r.run,(r.parent,r.split))!=(r.parent,r.split):
            raise ValueError('run identity conflict')
        tick, phase, streak=states.get(r.run,(r.tick-1,'wait',0))
        if r.tick<=tick: raise ValueError('nonmonotone')
        if r.reset:
            phase,streak='invalid',0
        elif phase=='wait' and r.start:
            phase,streak='approach',int(r.reached)
        elif phase=='approach':
            streak=streak+1 if r.reached else 0
            if streak>=2: phase='hold'
        elif phase=='hold' and not r.reached:
            phase,streak='recover',0
        elif phase=='recover':
            streak=streak+1 if r.reached else 0
            if streak>=2: phase='hold'
        states[r.run]=r.tick,phase,streak
        out.append(phase)
    return out

def main():
    a=Row('a','session_a','train',0)
    rows=[replace(a,tick=i,start=s,reached=g,reset=r)
          for i,(s,g,r) in enumerate([(0,0,0),(1,0,0),(0,1,0),(0,0,0),
                                       (0,1,0),(0,1,0),(0,0,0),(0,1,0),
                                       (0,1,0),(1,1,1),(1,1,0)])]
    expect=['wait','approach','approach','approach','approach','hold','recover','recover','hold','invalid','invalid']
    assert segments(rows)==expect
    assert all(segments(rows[:i])==expect[:i] for i in range(12))
    assert segments([replace(a,run='b',parent='session_b',split='test')])==['wait']
    assert expect[2]=='approach' # nearest-entry retrospect would label this hold
    for bad,why in [(rows+[a],'nonmonotone'),(rows+[replace(a,run='b',split='test')],'parent split leak'),
                   (rows+[replace(a,parent='other',tick=11)],'run identity conflict')]:
        try: segments(bad)
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    print('11 decisions: wait, approach, hold, recover, invalid; prefix invariant; 3 negatives passed')
if __name__=='__main__': main()
