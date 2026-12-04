"""Semantic ownership, integer ticks, no ROS and no actuator access."""
import itertools, json
from dataclasses import dataclass
@dataclass(frozen=True)
class Request:
    source: str
    epoch: int
    seq: int
    begin: int
    end: int
    width: int

class Gate:
    def __init__(self):
        self.epoch = 0
        self.mode = 'stage'
        self.now = 0
        self.last = {}
        self.active = {}
    def transition(self, mode):
        assert mode in ('stage', 'service', 'inhibit')
        self.epoch += 1
        self.mode = mode
        self.active.clear()
        self.last.clear()
    def submit(self, r):
        if r.source not in ('speech','emotion','jog'): return 'source'
        if r.epoch != self.epoch: return 'epoch'
        if not r.begin <= self.now < r.end or r.end-r.begin > 5: return 'window'
        if r.seq <= self.last.get(r.source,-1): return 'sequence'
        if not -100 <= r.width <= 100: return 'value'
        if r.source not in self.order(): return 'mode'
        self.last[r.source]=r.seq
        self.active[r.source]=r
        return 'ok'
    def order(self):
        return {'stage':('speech','emotion'), 'service':('jog',), 'inhibit':()}[self.mode]
    def tick(self, t):
        if t<self.now: raise ValueError('time reversal')
        self.now=t
        for s in self.order():
            r=self.active.get(s)
            if r and r.begin<=t<r.end: return (s,r.width)
        return ('none',0) # neutral intention, NOT an electrical disable

def verify():
    cases=0
    for mode in ('stage','service','inhibit'):
        for mask in itertools.product((False,True),repeat=3):
            src=('speech','emotion','jog')
            expected=('jog' if mask[2] else 'none') if mode=='service' else (
                ('speech' if mask[0] else 'emotion' if mask[1] else 'none') if mode=='stage' else 'none')
            for perm in itertools.permutations(src):
                g=Gate(); g.transition(mode)
                for s in perm:
                    if mask[src.index(s)]: g.submit(Request(s,g.epoch,1,0,3,27))
                assert g.tick(0)[0]==expected
                assert g.tick(3)==('none',0)
                cases+=1
    g=Gate(); g.transition('stage')
    make=lambda s,n,a,b,v:Request(s,g.epoch,n,a,b,v)
    assert g.submit(make('emotion',0,0,5,30))=='ok'
    assert g.submit(make('speech',1,0,2,-40))=='ok'
    assert g.tick(1)==('speech',-40)
    assert g.tick(2)==('emotion',30)
    assert g.submit(make('speech',1,2,4,50))=='sequence'
    assert g.submit(make('speech',2,2,5,999))=='value'
    assert g.submit(make('speech',2,2,5,7))=='ok'
    old=make('speech',3,2,5,7)
    g.transition('service'); assert g.submit(old)=='epoch'
    assert g.tick(2)==('none',0)
    assert g.submit(make('jog',0,2,4,4))=='ok'
    assert g.tick(3)==('jog',4)
    assert g.tick(4)==('none',0)
    return {'matrix_cases':cases,'mode_count':3,'masks':8,'orders':6,'result':'pass'}
if __name__=='__main__': print(json.dumps(verify(),indent=2))
