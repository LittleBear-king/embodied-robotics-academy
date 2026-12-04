"""Offline evidence classifier, no I/O other than summary, no device semantics."""
from itertools import product

def review(samples, start=0, epoch='A'):
    # Values: 0 asserted, 1 deasserted, None missing. Exact data identity.
    if start is None:
        return ('UNKNOWN',),()
    if any(t!=start+i or e!=epoch or
           (v is not None and (type(v) is not int or v not in (0,1)))
           for i,(t,e,v) in enumerate(samples)):
        return ('INVALID',),()
    labels=[]
    persistent=[]
    run=0
    for i,(_,_,value) in enumerate(samples):
        if i<3:
            labels.append({0:'START_ASSERTED',1:'START_CLEAR',None:'UNKNOWN'}[value])
        else:
            labels.append({0:'POST_ASSERTED',1:'POST_CLEAR',None:'UNKNOWN'}[value])
            run=run+1 if value==0 else 0
            if run==2:
                persistent.append(start+i)
    return tuple(labels),tuple(persistent)

def fixture(values):
    return tuple((i,'A',v) for i,v in enumerate(values))

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

for inputs,want in [
    ((0,0,0,1,1), (('START_ASSERTED',)*3+('POST_CLEAR',)*2,())),
    ((0,0,0,0,0), (('START_ASSERTED',)*3+('POST_ASSERTED',)*2,(4,))),
    ((1,1,0,0,1), (('START_CLEAR','START_CLEAR','START_ASSERTED','POST_ASSERTED','POST_CLEAR'),())),
    ((1,0,1,0,None,0), (('START_CLEAR','START_ASSERTED','START_CLEAR','POST_ASSERTED','UNKNOWN','POST_ASSERTED'),())),
    ((None,0,1,1,0,0,0,1,0,0),
       (('UNKNOWN','START_ASSERTED','START_CLEAR','POST_CLEAR','POST_ASSERTED',
         'POST_ASSERTED','POST_ASSERTED','POST_CLEAR','POST_ASSERTED','POST_ASSERTED'),(5,9)))
]:
    eq(review(fixture(inputs)),want)
eq(review(fixture((0,0,0,0,0)),start=None),(('UNKNOWN',),()))
eq(review(((0,'A',0),(1,'B',0))), (('INVALID',),()))
eq(review(((0,'A',0),(2,'A',0))), (('INVALID',),()))
eq(review(((0,'A',False),)), (('INVALID',),()))
eq(review(((0,'A',0),(0,'A',0))), (('INVALID',),()))
eq(review(tuple((t+10,e,v) for t,e,v in fixture((0,0,0,0,0))),10)[1],(14,))

count=0
for seq in product((0,1,None),repeat=8):
    post=seq[3:]
    # Independent pattern oracle: sentinel breaks groups, take starts of maximal 00... runs.
    post_symbols=''.join({0:'A',1:'C',None:'?'}[v] for v in post)
    onset=tuple(i+4 for i in range(len(post_symbols)-1)
                if post_symbols[i:i+2]=='AA' and (i==0 or post_symbols[i-1]!='A'))
    eq(review(fixture(seq))[1],onset)
    count+=1
print(f'MC075: fixed temporal/identity checks; {count} exhaustive trace contrasts passed')
