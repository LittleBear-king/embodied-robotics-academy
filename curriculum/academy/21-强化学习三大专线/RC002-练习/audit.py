"""Run with Python 3, no imports beyond the standard library, no devices."""
from dataclasses import dataclass, replace
from collections import Counter
@dataclass(frozen=True)
class Trial:
    name: str
    session: int
    split: str
    goal: int
    positions: tuple
    declared_success: bool = True
    synchronized: bool = True
    observable: bool = True
    reset: bool = False

def verdict(r):
    if r.goal not in (-1,1) or not r.positions: return 'schema'
    if not r.synchronized: return 'clock'
    if not r.observable: return 'hidden'
    if r.reset: return 'intervention'
    p=r.positions
    if any(abs(x)>5 for x in p): return 'boundary'
    if any(abs(b-a)>2 for a,b in zip(p,p[1:])): return 'step'
    if p[0]!=0: return 'start'
    if len(p)<3 or any(x!=r.goal*4 for x in p[-3:]): return 'hold'
    return 'pass'

def audit(rows):
    seen=set()
    sessions={}
    for r in rows:
        if r.name in seen: raise ValueError('duplicate')
        seen.add(r.name)
        if sessions.setdefault(r.session,r.split)!=r.split: raise ValueError('leak')
    return Counter(verdict(r) for r in rows)

def fixture():
    base=Trial('a',1,'train',1,(0,1,2,3,4,4,4))
    return [base,replace(base,name='b',goal=-1,positions=(0,-2,-4,-4,-4)),
            replace(base,name='c',session=2,split='test',positions=(0,1,2,3,4)),
            replace(base,name='d',positions=(0,4,4,4)),replace(base,name='e',reset=True),
            replace(base,name='f',synchronized=False),replace(base,name='g',observable=False),
            replace(base,name='h',session=2,split='test',declared_success=False)]
def main():
    rows=fixture()
    actual=audit(rows)
    assert actual=={'pass':3,'hold':1,'step':1,'intervention':1,'clock':1,'hidden':1}
    assert audit(list(reversed(rows)))==actual
    predicted=[r.declared_success for r in rows]
    truth=[verdict(r)=='pass' for r in rows]
    confusion=Counter(zip(predicted,truth))
    assert confusion=={(True,True):2,(True,False):5,(False,True):1}
    assert verdict(replace(rows[0],positions=(0,2,4,6,4,4,4)))=='boundary'
    assert verdict(replace(rows[0],goal=0))=='schema'
    for bad,why in [(rows[0],'duplicate'),(replace(rows[0],name='i',split='test'),'leak')]:
        try: audit(rows+[bad])
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    print('accepted:',[r.name for r in rows if verdict(r)=='pass'])
    print('rejections:',sorted(actual.items()))
    print('baseline TP=2 FP=5 FN=1 TN=0; duplicate/leak negative controls passed')
if __name__=='__main__': main()
