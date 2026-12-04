"""Synthetic slots and relative offsets only, no real buffers or interfaces."""
from itertools import product

def window(capacity,stride,off,length,prefix):
    if not (capacity>0 and stride>0 and 0<=prefix<=stride and 0<=off<capacity
            and capacity%stride==0 and length>0):
        return 'INVALID'
    frame,i=divmod(off,stride)
    if i<prefix or length>stride-i:
        return 'OUTSIDE_FRAME'
    return frame,i,i+length

RULE={('FREE','hold'):'HELD',('HELD','lend'):'LOAN',
      ('LOAN','return'):'HELD',('HELD','free'):'FREE'}

def replay(plan,num=2):
    state=['FREE']*num
    history=[tuple(state)]
    rejected=[]
    for idx,(op,key) in enumerate(plan):
        nxt=RULE.get((state[key],op)) if 0<=key<num else None
        if nxt is None:
            rejected.append(idx)
        else:
            state[key]=nxt
        history.append(tuple(state))
    return tuple(history),tuple(rejected)

PLAN=(('hold',0),('lend',0),('hold',0),('hold',1),('free',0),
      ('return',0),('free',0),('free',1),('return',1))

def check(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    states,reject=replay(PLAN)
    fixed=[
        ('left',window(24,8,2,6,2),(0,2,8)),
        ('next',window(24,8,10,2,2),(1,2,4)),
        ('prefix',window(24,8,9,1,2),'OUTSIDE_FRAME'),
        ('cross-slot',window(24,8,7,2,2),'OUTSIDE_FRAME'),
        ('end-empty',window(24,8,24,1,2),'INVALID'),
        ('zero',window(24,8,23,0,2),'INVALID'),
        ('layout',window(25,8,0,2,2),'INVALID'),
        ('rejects',reject,(2,4,8)),
        ('same-loan',states[2],states[3]),
        ('simultaneous',states[4],('LOAN','HELD')),
        ('last',states[-1],('FREE','FREE')),
        ('invalid-key',replay((('hold',-1),))[1],(0,)),
    ]
    for t in fixed: check(*t)
    grid=0
    for n,s in product((1,2,3),(1,2,3,4,5)):
        cap=n*s
        for off,length,prefix in product(range(-1,cap+1),range(0,s+2),range(s+1)):
            flat=[(j,k) for j in range(n) for k in range(s)]
            if off not in range(len(flat)) or length<1:
                expected='INVALID'
            else:
                j,a=flat[off]
                subset={(j,k) for k in range(prefix,s)}
                seen=flat[off:off+length]
                expected=(j,a,a+length) if len(seen)==length and set(seen)<=subset else 'OUTSIDE_FRAME'
            check((n,s,off,length,prefix),window(cap,s,off,length,prefix),expected)
            grid+=1
    # Independently impute balances from acquired and returned tokens.
    actions=('hold','lend','return','free')
    ns=0
    for seq in product(actions,repeat=5):
        actual,bad=replay(tuple((op,0) for op in seq),num=1)
        taken=loaned=0
        expected_bad=[]
        check('initial',actual[0],('FREE',))
        for i,op in enumerate(seq):
            x=taken+int(op=='hold')-int(op=='free')
            y=loaned+int(op=='lend')-int(op=='return')
            if 0<=y<=x<=1:
                taken,loaned=x,y
            else:
                expected_bad.append(i)
            label='LOAN' if loaned else ('HELD' if taken else 'FREE')
            check((seq,i),actual[i+1],(label,))
            ns+=1
        check(seq,bad,tuple(expected_bad))
    print('LN051 synthetic UMEM ledger')
    print(f'fixed={len(fixed)} window_grid={grid} balance_points={ns}')
    print('24=3 slots * 8 cells; 2 prefix cells per slot, at most 6 content cells')
    print('offset 7 length 2 is inside whole region but crosses a slot')
    print('state trace rejects step indices 2,4,8; final both free')

if __name__=='__main__': main()
