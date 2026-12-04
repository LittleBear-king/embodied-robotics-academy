from itertools import product

def step(rows):
    mode, run = 'normal', 0
    trace = []
    for x in rows:
        goes = x is not None and (x >= 7 if mode == 'normal' else x <= 3)
        run = run + 1 if goes else 0
        if run >= (2 if mode == 'normal' else 3):
            mode = 'degraded' if mode == 'normal' else 'normal'
            run = 0
        trace.append((mode, run))
    return trace

def oracle(rows):
    trace = []
    mode, start = 'normal', 0
    for i in range(len(rows)):
        allowed = {7,8,9} if mode == 'normal' else {0,1,2,3}
        ends = next((j for j in range(i,start-1,-1) if rows[j] not in allowed), start-1)
        length = i - ends
        if length == (2 if mode == 'normal' else 3):
            mode, start = ('degraded' if mode == 'normal' else 'normal'), i+1
            length = 0
        trace.append((mode,length))
    return trace

def check(rows, want=None):
    a,b = step(rows), oracle(rows)
    if a != b or (want is not None and a != want):
        raise RuntimeError((rows,a,b,want))
    return a

def main():
    N,D='normal','degraded'
    anchors = [
        ((), []),
        ((7,6,7,6),[(N,1),(N,0),(N,1),(N,0)]),
        ((7,7,4,3,3,3),[(N,1),(D,0),(D,0),(D,1),(D,2),(N,0)]),
        ((7,None,7),[(N,1),(N,0),(N,1)]),
        ((7,7,3,None,3,3),[(N,1),(D,0),(D,1),(D,0),(D,1),(D,2)]),
        ((9,9,0,0,0,9,9),[(N,1),(D,0),(D,1),(D,2),(N,0),(N,1),(D,0)]),
        ((7,7,4,4,4,4),[(N,1),(D,0),(D,0),(D,0),(D,0),(D,0)]),
        ((7,7,3,3,4,3,3),[(N,1),(D,0),(D,1),(D,2),(D,0),(D,1),(D,2)]),
    ]
    for i, (rows,want) in enumerate(anchors,1):
        print(i, check(rows,want))
    count = 0
    for n in range(7):
        for rows in product((3,4,6,7,None),repeat=n):
            prior, last, m = 'normal', None, 0
            for i, (mode, run) in enumerate(check(rows)):
                if prior != mode:
                    if last is not None and i-last < (2 if mode == 'degraded' else 3):
                        raise RuntimeError(('transition-gap', rows))
                    last, m = i, m+1
                prior = mode
            if m > (n+1)//2:
                raise RuntimeError(('transition-count', rows))
            count += 1
    print('exhaustive',count,'symbol (not physical timing)')

if __name__ == '__main__':
    main()
