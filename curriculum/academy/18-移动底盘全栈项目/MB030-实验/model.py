from fractions import Fraction as F
import json
from pathlib import Path

def replay(events, *, bound=4, timeout=3, signs=(1,-1), caps=(4,4)):
    if type(bound) is not int or bound <= 0 or type(timeout) is not int or timeout < 0:
        raise ValueError('contract')
    if len(signs)!=2 or any(type(s) is not int or abs(s)!=1 for s in signs):
        raise ValueError('signs')
    if len(caps)!=2 or any(type(x) is not int or x<=0 for x in caps):
        raise ValueError('caps')
    epoch=last=command=None
    seen=set()
    prev=-1
    for t, op, *args in events:
        if type(t) is not int or t<=prev:
            raise ValueError('time order')
        prev=t
        if op=='link':
            new, = args
            if not isinstance(new,str) or not new or new in seen:
                raise ValueError('epoch identity')
            seen.add(new)
            epoch, last, command = new, None, None
            reason='new_epoch'
        elif op=='down':
            if args:
                raise ValueError('arity')
            epoch=last=command=None
            reason='down'
        elif op=='cmd':
            token,seq,born,v,w=args
            if any(type(z) is not int for z in (seq,born,v,w)) or min(seq,born)<0:
                raise ValueError('command fields')
            if epoch is None or token!=epoch:
                reason='wrong_epoch'
            elif not 0<=t-born<=timeout:
                reason='bad_age'
            elif last is not None and seq<=last:
                reason='not_new'
            else:
                last, command=seq,(born,v-w,v+w)
                reason='accepted'
        elif op=='tick' and not args:
            reason='tick'
        else:
            raise ValueError('operation')
        ideal=limited=None
        output=(0,0)
        if epoch is None:
            mode='offline'
        elif command is None:
            mode='awaiting'
        elif t-command[0]>timeout:
            mode='expired'
        else:
            mode='active'
            ideal=command[1:]
            scale=min([F(1)] + [F(min(bound,c),abs(y)) for c,y in zip(caps,ideal) if y])
            limited=tuple(scale*y for y in ideal)
            output=tuple(s*y for s,y in zip(signs,limited))
        yield [t,reason,mode,epoch,last,ideal,
               None if limited is None else list(map(str,limited)),list(map(str,output))]

if __name__=='__main__':
    events=json.loads(Path(__file__).with_name('cases.json').read_text(encoding='utf-8'))
    print(json.dumps(list(replay(events)),separators=(',',':')))
