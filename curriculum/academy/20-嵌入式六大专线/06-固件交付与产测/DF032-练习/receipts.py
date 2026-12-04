from itertools import product

def decide(rows):
    have = []
    for tick, kind, key, size, token in rows:
        if key != 'M7' or size != 4 or token != 'jade':
            continue
        if kind in ('D','W'):
            have.append((tick,kind))
    d = [t for t,k in have if k == 'D']
    w = [t for t,k in have if k == 'W']
    if d and w and min(d) < max(w):
        return 'WRITE_EVIDENCED'
    if d:
        return 'DOWNLOAD_ONLY'
    return 'DOWNLOAD_UNPROVEN'

def equal(x,y):
    if x != y:
        raise RuntimeError(f'{x!r} != {y!r}')

def main():
    d = (3,'D','M7',4,'jade')
    w = (4,'W','M7',4,'jade')
    rows = [
        ((), 'DOWNLOAD_UNPROVEN'),
        ((d,), 'DOWNLOAD_ONLY'),
        ((w,), 'DOWNLOAD_UNPROVEN'),
        ((d,w), 'WRITE_EVIDENCED'),
        ((w,d), 'WRITE_EVIDENCED'),
        ((d,d), 'DOWNLOAD_ONLY'),
        ((d,(3,*w[1:])), 'DOWNLOAD_ONLY'),
        ((d,(2,*w[1:])), 'DOWNLOAD_ONLY'),
        ((d,(4,'W','M8',4,'jade')), 'DOWNLOAD_ONLY'),
        ((d,(4,'W','M7',3,'jade')), 'DOWNLOAD_ONLY'),
        ((d,(4,'W','M7',4,'sand')), 'DOWNLOAD_ONLY'),
        (((2,'A','M7',4,'jade'),), 'DOWNLOAD_UNPROVEN'),
    ]
    for fixture,want in rows:
        equal(decide(fixture),want)
    count = 0
    for dk,wk,dt,wt,ds,ws,da,wa in product(range(2),range(2),range(3),range(3),range(2),range(2),range(2),range(2)):
        d = (dt,'D',('M8','M7')[dk],3+ds,('sand','jade')[da])
        w = (wt,'W',('M8','M7')[wk],3+ws,('sand','jade')[wa])
        valid_d = dk*ds*da
        valid_w = wk*ws*wa
        score = valid_d + valid_d*valid_w*(dt < wt)
        equal(decide((w,d)), ('DOWNLOAD_UNPROVEN','DOWNLOAD_ONLY','WRITE_EVIDENCED')[score])
        count += 1
    print(f'PASS fixed={len(rows)} independent={count} synthetic_only')

if __name__ == '__main__':
    main()
