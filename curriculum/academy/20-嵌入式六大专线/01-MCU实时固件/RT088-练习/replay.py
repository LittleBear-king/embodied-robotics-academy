from csv import DictReader
from hashlib import sha256
from pathlib import Path

def iterative(seed,n):
    for i in range(n):
        seed=(5*seed+3)%97
        yield (i,seed,seed%9-4)

def closed(seed,n):
    four_inverse=73
    return tuple((i,z,z%9-4) for i in range(n)
                 for power in (pow(5,i+1,97),)
                 for z in ((power*seed+3*(power-1)*four_inverse)%97,))

def replay(rows,origin):
    now=origin
    report=[]
    for _,_,offset in rows:
        report.append((now,now+offset,'over' if offset>2 else 'within'))
        now+=10
    return tuple(report)

def reference(rows,origin):
    return tuple((origin+10*i,actual,'within' if actual<=origin+10*i+2 else 'over')
                 for i,_,offset in rows
                 for actual in (origin+10*i+offset,))

def main():
    path=Path(__file__).with_name('fixture.csv')
    raw=path.read_bytes()
    expected_sha='c5f82320eb958c1eb36b72f88bf45767edb1b0b8615b90547d87687dec11552b'
    got_sha=sha256(raw).hexdigest()
    if got_sha!=expected_sha:
        raise RuntimeError(('dataset-hash',got_sha))
    print('dataset',got_sha)
    fixture=tuple(tuple(int(row[c]) for c in ('step','state','offset'))
                  for row in DictReader(raw.decode('ascii').splitlines()))
    expect=((0,3,'over'),(10,12,'within'),(20,24,'over'),(30,26,'within'),
            (40,41,'within'),(50,46,'within'),(60,63,'over'),(70,70,'within'))
    for _ in range(3):
        if tuple(iterative(8,8))!=fixture or closed(8,8)!=fixture or replay(fixture,0)!=expect:
            raise RuntimeError('fixture regression')
    for row in expect:
        print(*row)
    cases=0
    for seed in range(97):
        for n in range(21):
            rows=tuple(iterative(seed,n))
            if rows!=closed(seed,n):
                raise RuntimeError(('generator',seed,n))
            if replay(rows,0)!=reference(rows,0) or replay(rows,13)!=reference(rows,13):
                raise RuntimeError(('replay',seed,n))
            cases+=1
    print('grid',cases,'paper ticks; fixture checked three times')
if __name__=='__main__':
    main()
