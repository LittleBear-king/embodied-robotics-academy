"""Pure classroom local increment; no device, time or environment access."""
import json
import math
from pathlib import Path

CUTOFF=2**-5

def factors(a):
    if not math.isfinite(a):
        raise ValueError('finite angle required')
    if a==0:
        return 1.,a
    if abs(a)<=CUTOFF:
        q=a*a
        return 1+q*(-1/6+q*(1/120-q/5040)), a*(1/2+q*(-1/24+q*(1/720-q/40320)))
    h=a/2
    u=math.sin(h)/h
    return math.cos(h)*u, math.sin(h)*u

def step(s,a):
    if not math.isfinite(s): raise ValueError('finite length required')
    x,y=factors(a)
    return s*x,s*y

def naive(a):
    return (1-math.cos(a))/a if a else a

if __name__=='__main__':
    numbers=json.loads(Path(__file__).with_name('cases.json').read_text())
    for a in numbers:
        x,y=factors(a)
        print(f'{a:+.9e} {x:+.12e} {y:+.12e} {naive(a):+.12e}')
