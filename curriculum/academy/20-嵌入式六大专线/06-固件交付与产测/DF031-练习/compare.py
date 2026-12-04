from itertools import product

def compare(current, incoming):
    if any(type(v) is not tuple or len(v) != 3 or any(type(n) is not int or n < 0 for n in v) for v in (current, incoming)):
        return 'INVALID'
    return 'OLDER' if incoming < current else 'SAME' if incoming == current else 'NEWER'

def review(current, incoming, targets, board, floor, serial, witness):
    relation = compare(current,incoming)
    if relation == 'INVALID' or witness not in ('YES','NO','UNKNOWN') or any(type(n) is not int or n < 0 for n in (floor,serial)):
        return ('INVALID',)
    compat = 'UNKNOWN' if targets is None or board is None else ('YES' if board in targets else 'NO')
    fresh = 'YES' if serial > floor else 'NO'
    gates = (witness, compat, fresh)
    return (('DENY' if 'NO' in gates else 'UNPROVEN' if 'UNKNOWN' in gates else 'PAPER_ELIGIBLE'), relation, *gates)

def check(got,want):
    if got != want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    v, w = (1,9,9), (1,10,0)
    fixed = [
        ((v,w,('OLD',),'NEW',10,11,'YES'), ('DENY','NEWER','YES','NO','YES')),
        ((v,w,('NEW',),'NEW',10,11,'YES'), ('PAPER_ELIGIBLE','NEWER','YES','YES','YES')),
        ((w,v,('NEW',),'NEW',10,11,'YES'), ('PAPER_ELIGIBLE','OLDER','YES','YES','YES')),
        ((v,w,('NEW',),'NEW',10,10,'YES'), ('DENY','NEWER','YES','YES','NO')),
        ((v,v,('NEW',),'NEW',10,11,'YES'), ('PAPER_ELIGIBLE','SAME','YES','YES','YES')),
        ((v,w,None,'NEW',10,11,'YES'), ('UNPROVEN','NEWER','YES','UNKNOWN','YES')),
        ((v,w,(),'NEW',10,11,'YES'), ('DENY','NEWER','YES','NO','YES')),
        ((v,w,('NEW',),None,10,11,'UNKNOWN'), ('UNPROVEN','NEWER','UNKNOWN','UNKNOWN','YES')),
        (((True,1,1),w,('NEW',),'NEW',10,11,'YES'), ('INVALID',)),
        ((v,w,('NEW',),'NEW',10,-1,'YES'), ('INVALID',)),
    ]
    for case, want in fixed:
        check(review(*case),want)
    n = 0
    versions = list(product(range(3), repeat=3))
    for cur, inc, ci, fi, wi in product(versions, versions, range(3), range(2), range(3)):
        ranks = [sum(k * base for k, base in zip(version, (9,3,1))) for version in (cur,inc)]
        rel = ['OLDER','SAME','NEWER'][(ranks[1]>ranks[0])-(ranks[1]<ranks[0])+1]
        labels = ('NO','UNKNOWN','YES')
        want = (('DENY','UNPROVEN','PAPER_ELIGIBLE')[min(ci,fi*2,wi)], rel,labels[wi], labels[ci], labels[fi*2])
        check(review(cur,inc,(('OLD',),None,('NEW',))[ci],'NEW',20,20+fi,labels[wi]),want)
        n += 1
    print(f'PASS fixed={len(fixed)} independent={n} synthetic_only')

if __name__ == '__main__':
    main()
