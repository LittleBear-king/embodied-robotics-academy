"""Synthetic missing fields, causal bounded forward fill and selection audit."""
from dataclasses import dataclass, replace
from collections import Counter
@dataclass(frozen=True)
class Row:
    run:str; source:str; split:str; tick:int; mode:str
    action:int|None; observed:int|None; audit:int

def prepare(rows,max_age):
    if max_age<0: raise ValueError('negative age')
    sources,runs,last,clock,out={}, {}, {}, {}, []
    for r in rows:
        if sources.setdefault(r.source,r.split)!=r.split: raise ValueError('split leak')
        if runs.setdefault(r.run,(r.source,r.split))!=(r.source,r.split): raise ValueError('run identity')
        if r.tick<=clock.get(r.run,r.tick-1): raise ValueError('nonmonotone')
        clock[r.run]=r.tick
        if r.observed is not None: last[r.run]=(r.tick,r.mode,r.observed)
        if r.run in last and last[r.run][1]!=r.mode: last.pop(r.run)
        age=None
        obs=None
        if r.run in last:
            t,_,v=last[r.run]
            if r.tick-t<=max_age: age,obs=r.tick-t,v
        status='label_missing' if r.action is None else 'input_missing' if obs is None else 'valid'
        out.append((status,obs,age))
    return out

def main():
    a=Row('a','boot0','train',0,'slow',0,0,0)
    rows=[a,replace(a,tick=1,observed=None,audit=1),
          replace(a,tick=2,observed=None,audit=2),replace(a,tick=3,mode='fast',observed=None,audit=4),
          replace(a,tick=4,mode='fast',action=None,observed=5,audit=5),
          replace(a,tick=5,mode='fast',action=1,observed=6,audit=6)]
    rows += [replace(a,run='b',source='boot1',split='test',observed=None,audit=9)]
    actual=prepare(rows,1)
    assert actual==[('valid',0,0),('valid',0,1),('input_missing',None,None),
                    ('input_missing',None,None),('label_missing',5,0),('valid',6,0),('input_missing',None,None)]
    assert all(prepare(rows[:i],1)==actual[:i] for i in range(len(rows)+1))
    assert Counter(x[0] for x in prepare(rows,0))=={'valid':2,'input_missing':4,'label_missing':1}
    assert [r.audit for r,x in zip(rows,actual) if x[0]=='valid']==[0,1,6]
    for bad,why in [(rows+[a],'nonmonotone'),(rows+[replace(a,run='z',split='test')],'split leak')]:
        try: prepare(bad,1)
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    print('strict retains 2/7; bounded causal policy 3/7; zero stays zero; no future/cross-mode fill')
if __name__=='__main__': main()
