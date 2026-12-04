"""Synthetic tokens only. No interfaces, actual buffers, or clock."""
from collections import deque
from itertools import product

def replay(ops, cap, supply):
    ring=[None]*cap
    held=set()
    read=write=0
    report=[]
    for op,key in ops:
        live={k for k in ring if k is not None}
        if op=='put':
            if key in live or key in held: event='BAD_OWNER'
            elif write-read==cap: event='FULL'
            else:
                ring[write%cap]=key
                write+=1
                event='OK'
        elif op=='pop':
            if write==read: event='EMPTY'
            else:
                idx=read%cap
                held.add(ring[idx])
                ring[idx]=None
                read+=1
                event='OK'
        elif key in held:
            held.remove(key)
            event='OK'
        else:
            event='BAD_OWNER'
        order=tuple(ring[i%cap] for i in range(read,write))
        report.append((event,read%cap,write%cap,order,tuple(sorted(held)),
                       supply-(write-read)-len(held)))
    return tuple(report)

def reference(ops,cap,supply):
    q=deque()
    private=set()
    reads=writes=0
    result=[]
    for op,key in ops:
        if op=='put' and key not in set(q)|private and len(q)<cap:
            q.append(key)
            writes+=1
            code='OK'
        elif op=='pop' and q:
            private.add(q.popleft())
            reads+=1
            code='OK'
        elif op=='release' and key in private:
            private.remove(key)
            code='OK'
        else:
            code=('FULL' if op=='put' and key not in set(q)|private
                  else 'EMPTY' if op=='pop' else 'BAD_OWNER')
        free=supply-len(q)-len(private)
        if free<0 or set(q)&private or len(q)!=len(set(q)):
            raise SystemExit('conservation failed')
        result.append((code,reads%cap,writes%cap,tuple(q),tuple(sorted(private)),free))
    return tuple(result)

PLAN=(('put',0),('put',1),('put',2),('pop',0),('put',2),
      ('pop',0),('pop',0),('pop',0),('put',1),
      ('release',1),('put',1),('pop',0))

def check(tag,a,b):
    if a!=b: raise SystemExit(f'{tag}: {a!r} != {b!r}')

def main():
    t=replay(PLAN,2,3)
    fixed=[
      ('full equal',t[1],('OK',0,0,(0,1),(),1)),
      ('full rejects',t[2],('FULL',0,0,(0,1),(),1)),
      ('partial then wrap',t[4],('OK',1,1,(1,2),(0,),0)),
      ('empty equal',t[6],('OK',1,1,(),(0,1,2),0)),
      ('empty rejects',t[7][0],'EMPTY'),
      ('held rejects',t[8][0],'BAD_OWNER'),
      ('release then available',t[9][-1],1),
      ('only one left to consume',t[10][3],(1,)),
      ('paired representation',t,reference(PLAN,2,3)),
    ]
    for case in fixed:check(*case)
    seq=tuple((o,k) for o in ('put','release') for k in range(3))+(('pop',0),)
    n=0
    for cap in (1,2,3):
        for ops in product(seq,repeat=5):
            check((cap,ops),replay(ops,cap,3),reference(ops,cap,3));n+=1
    print('LN057 synthetic queue occupancy')
    print(f'fixed={len(fixed)} sequence_grid={n}')
    print('capacity=2; same modulo (1,1): full=2 with 1 held; empty=0 with 3 held')
    print('full can leave 1 pool slot; empty can leave 0; pop does not release a frame')

if __name__=='__main__': main()
