"""Synthetic library snapshot joins. No live data."""
from bisect import bisect_left
from csv import DictReader
from io import StringIO
from itertools import product

COLUMNS = ('shelf', 'tick', 'count')

def decode(s):
    f = DictReader(StringIO(s))
    if tuple(f.fieldnames or ()) != COLUMNS:
        raise ValueError('schema')
    rows, seen = [], set()
    for row in f:
        if set(row) != set(COLUMNS) or any(v is None for v in row.values()):
            raise ValueError('ragged')
        k, t, v = (row[k] for k in COLUMNS)
        if k not in ('A','B') or not t.isascii() or not t.isdecimal():
            raise ValueError('shelf/tick')
        if v and (not v.isascii() or not v.isdecimal()):
            raise ValueError('count')
        t = int(t)
        if (k,t) in seen:
            raise ValueError('duplicate')
        seen.add((k,t))
        rows.append((k,t,None if v == '' else int(v)))
    return rows

def scan(rows,k,q,tol):
    offsets = {t:(abs(t-q),v) for s,t,v in rows if s==k and abs(t-q)<=tol}
    if not offsets:
        return 'no-match', (), None
    d = min(x[0] for x in offsets.values())
    ts = tuple(sorted(t for t,(off,_) in offsets.items() if off==d))
    if len(ts)>1:
        return 'tie', ts, None
    v = offsets[ts[0]][1]
    return ('null' if v is None else 'value'), ts, v

def index(rows,k,q,tol):
    xs = sorted((t,v) for s,t,v in rows if s==k)
    ticks = [t for t,_ in xs]
    j = bisect_left(ticks,q)
    near = xs[max(0,j-1):j+1]
    near = [(t,v) for t,v in near if abs(t-q)<=tol]
    if not near:
        return 'no-match', (), None
    if len(near)==2 and 2*q==sum(t for t,_ in near):
        return 'tie', tuple(t for t,_ in near), None
    t,v = min(near,key=lambda tv:abs(tv[0]-q))
    return ('null' if v is None else 'value'), (t,), v

def require(ok, case):
    if not ok:
        raise RuntimeError(case)

def main():
    n=0
    for labels in product(('missing','',0,2),repeat=4):
        rows=[('A',2*i,None if v=='' else v) for i,v in enumerate(labels) if v!='missing']
        rows += [('B',3,8)]
        for q,tol,k in product(range(9),range(5),('A','B')):
            require(scan(rows,k,q,tol)==index(rows[::-1],k,q,tol),(rows,k,q,tol))
            n+=1
    payload='shelf,tick,count\nA,4,\nA,6,0\nB,5,9\n'
    rows=decode(payload)
    examples=[(5,0,('no-match',(),None)),(5,1,('tie',(4,6),None)),
              (4,0,('null',(4,),None)),(6,0,('value',(6,),0))]
    for q,tol,want in examples:
        require(scan(rows,'A',q,tol)==want==index(rows,'A',q,tol),want)
    for bad in ('A,04,3','A,8','A,8,NA','A,8,0,9','C,8,2'):
        try:
            decode(payload+bad+'\n')
        except ValueError:
            pass
        else:
            raise RuntimeError(bad)
    print('exact pairs:', n)
    print('manual:', examples)
    print('invalid inputs: 5')
if __name__=='__main__':
    main()
