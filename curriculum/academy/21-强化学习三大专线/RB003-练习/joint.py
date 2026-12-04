"""Offline position-interface specimen: not a device driver."""
import argparse, json, math
from pathlib import Path
P=Path(__file__).resolve().parent
def record():
    d=json.loads((P/'anchors.json').read_text())
    if d['version']!='rb3.v1' or d['units']!=['count','rad']: raise ValueError('unknown schema')
    return d
def unwrap(c, c0, period):
    if type(c)!=int or not 0<=c<period: raise ValueError('invalid encoder count')
    x=(c-c0)%period
    if 2*x==period: raise ValueError('half turn is ambiguous')
    return x-period if 2*x>period else x
def state(c, j, fault='none'):
    x=unwrap(c,j['zero_count'],j['period'])
    return j['qref_rad']+ (1 if fault=='same_sign' else j['sign'])*2*math.pi*x/j['period']
def command(q, j):
    if not math.isfinite(q): raise ValueError('nonfinite position')
    x=(q-j['qref_rad'])*j['period']/(2*math.pi)*j['sign']
    n=round(x)
    if 2*abs(n)>=j['period']: raise ValueError('out of unambiguous branch')
    return (j['zero_count']+n)%j['period']
def run(fault):
    d=record(); good=True
    for a in d['samples']:
        j=d['joints'][a['axis']]
        q=state(a['count'],j,fault)
        c=command(a['ref_rad'],j)
        ok=abs(q-a['ref_rad'])<1e-10 and c==a['count']
        good &= ok
        print(a['axis'],a['tag'],f'{q:+.6f} rad',c,'PASS' if ok else 'FAIL')
    return int(not good)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--fault',choices=['none','same_sign'],default='none')
    raise SystemExit(run(p.parse_args().fault))
