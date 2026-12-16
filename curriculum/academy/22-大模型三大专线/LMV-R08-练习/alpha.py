from fractions import Fraction as F
from pathlib import Path
import sys

def check(ok, case):
    if not ok:
        raise ValueError(case)

def over(s, b):
    p, a = s
    q, z = b
    return p + (1-a)*q, a + (1-a)*z

def prem(c, a):
    return F(c*a, 255**2), F(a, 255)

def q8(p):
    x = p * 255 + F(1, 2)
    return x.numerator // x.denominator

def main(mode):
    check(mode in ('good','twice','swap','early','dark'), 'unknown mode')
    for i, line in enumerate(Path('vectors.txt').read_text().splitlines()):
        if line.startswith('#'):
            continue
        row = list(map(int, line.split()))
        check(len(row) == 8 and all(0 <= n <= 255 for n in row), 'fixture')
        c,a,d,b,g,h,u,v = row
        s,t = prem(c,a), prem(d,b)
        if mode == 'twice':
            s = s[0]*s[1], s[1]
        if mode == 'swap':
            s,t = t,s
        p,z = over(s,t)
        check(0 <= p <= z <= 1, 'prem bounds')
        if mode == 'early':
            p = F(q8(p),255)
        out = []
        for bg in (g,h):
            x,y = over((p,z), prem(0 if mode == 'dark' else bg, 255))
            check(y == 1, 'opaque')
            out.append(q8(x))
        check(out == [u,v], f'vector {i}: {out} != {[u,v]}')
        print(i,*out)
    check(q8(F(1,510)) == 1 and q8(F(1,170)) == 2, 'ties')
    print('ties 1 2')

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'good')
