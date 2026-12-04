"""Paper-only eligibility gate. Nothing is enabled, executed, read or written."""
from itertools import product

def review(policy, evidence, prior_attempts, now, last):
    # cause_clear, local_ok, fresh_epoch, authorization, latch_review
    if policy not in ('TRANSIENT', 'LATCH'):
        return 'UNKNOWN'
    if (type(prior_attempts) is not int or not 0<=prior_attempts<=2 or
        type(now) is not int or now<0 or
        ((prior_attempts==0)!=(last is None)) or
        (last is not None and (type(last) is not int or not 0<=last<=now))):
        return 'INVALID'
    required=evidence[:4] if policy=='TRANSIENT' else evidence
    if False in required:
        return 'BLOCKED'
    if None in required:
        return 'UNKNOWN'
    if policy=='LATCH':
        return 'REVIEW_ONLY'
    if prior_attempts==2:
        return 'BUDGET_USED'
    if last is not None and now-last<3:
        return 'WAIT'
    return 'REVIEW_ONLY'

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

T,F,U=True,False,None
yes=(T,T,T,T,T)
for args,want in [
    (('TRANSIENT',yes,0,0,None),'REVIEW_ONLY'),
    (('TRANSIENT',yes,1,7,5),'WAIT'),
    (('TRANSIENT',yes,1,8,5),'REVIEW_ONLY'),
    (('TRANSIENT',yes,2,8,5),'BUDGET_USED'),
    (('TRANSIENT',(U,T,T,T,T),1,8,5),'UNKNOWN'),
    (('TRANSIENT',(U,T,F,T,T),1,8,5),'BLOCKED'),
    (('TRANSIENT',(T,T,T,F,T),1,8,5),'BLOCKED'),
    (('LATCH',(T,T,T,T,F),1,8,5),'BLOCKED'),
    (('LATCH',(T,T,T,T,U),1,8,5),'UNKNOWN'),
    (('LATCH',yes,1,3,3),'REVIEW_ONLY'),
    (('TRANSIENT',yes,0,0,0),'INVALID'),
    (('TRANSIENT',yes,1,1,2),'INVALID'),
    (('UNKNOWN',yes,1,1,1),'UNKNOWN')
]:
    eq(review(*args),want)

# Independent finite oracle uses set coverage and an explicit policy table.
keys=('cause','local','epoch','approval','latch')
count=0
grid=((0,0,None,'REVIEW_ONLY'),(1,1,0,'WAIT'),(1,2,0,'WAIT'),
      (1,3,0,'REVIEW_ONLY'),(1,4,0,'REVIEW_ONLY'),(2,8,0,'BUDGET_USED'))
for p,e,(attempts,now,last,tail) in product(
        ('TRANSIENT','LATCH'),product((T,F,U),repeat=5),grid):
    needed=set(keys) if p=='LATCH' else set(keys[:-1])
    proved={k for k,v in zip(keys,e) if v is T}
    denied={k for k,v in zip(keys,e) if v is F}
    table={(True,False):'BLOCKED',(True,True):'BLOCKED',(False,False):'UNKNOWN',
           (False,True):'REVIEW_ONLY' if p=='LATCH' else tail}
    want=table[(bool(denied & needed), needed<=proved)]
    eq(review(p,e,attempts,now,last),want)
    count+=1
print(f'MC077: 13 fixed cases, {count} independent eligibility contrasts passed')
