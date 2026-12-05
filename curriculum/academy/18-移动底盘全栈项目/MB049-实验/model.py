from pathlib import Path
from fractions import Fraction as F
import json

def replay(rows,ttl=3):
    if type(ttl) is not int or ttl<0:raise ValueError('ttl')
    state='blocked'
    era=origin=water=fence=command=None
    seen=set()
    prev=-1
    for t,op,*v in rows:
        if type(t) is not int or t<=prev:raise ValueError('supervisor order')
        prev=t
        age=t-origin if origin is not None else None
        expired=state=='active' and age-command[0]>ttl
        if expired:
            state,command='blocked',None
        if op=='reset':
            new,=v
            if not isinstance(new,str) or not new:raise ValueError('epoch name')
            if new in seen:
                reason='old_reset'
            else:
                seen.add(new)
                era,origin,water,fence,command=new,t,None,None,None
                state='blocked'
                reason='new_epoch'
        elif op=='fault' and not v:
            state,command='blocked',None
            reason='fault'
        elif op=='permit':
            token,=v
            if era is not None and token==era and state=='blocked' and not expired:
                state,fence='waiting',age
                reason='authorized'
            else:reason='permit_rejected'
        elif op=='cmd':
            token,s,born,speed=v
            if type(s) is not int or type(born) is not int or min(s,born)<0:raise ValueError('command metadata')
            speed=F(speed)
            if era is None or token!=era:
                reason='wrong_epoch'
            elif state=='blocked':
                reason='blocked_command'
            elif not 0<=age-born<=ttl or born<=fence:
                reason='wrong_birth'
            elif water is not None and s<=water:
                reason='not_new'
            else:
                state,water,command='active',s,(born,speed)
                reason='accepted'
        elif op=='tick' and not v:
            reason='expired' if expired else 'tick'
        else:raise ValueError('unknown event')
        u=command[1] if state=='active' else F(0)
        yield t,era,state,reason,expired,water,str(u)

if __name__=='__main__':
    book=json.loads(Path(__file__).with_name('cases.json').read_text())
    for k,card in book.items():
        print(k)
        for row in replay(card):
            print(','.join(str(x) if x is not None else '-' for x in row))
