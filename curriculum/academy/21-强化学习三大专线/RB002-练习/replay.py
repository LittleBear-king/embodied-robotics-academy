"""Pure Python, synthetic records only. Internally R maps body components to world."""
import json, math, pathlib, argparse
ROOT=pathlib.Path(__file__).resolve().parent

def vec(x):
    if not isinstance(x,list) or len(x)!=3 or any(type(v) not in (float,int) or not math.isfinite(v) for v in x):
        raise ValueError("expected 3 finite components")
    return x

def dot(a,b): return sum(x*y for x,y in zip(a,b,strict=True))
def tr(a): return list(map(list,zip(*a,strict=True)))
def mul(a,x): return [dot(row,x) for row in a]
def sub(a,b): return [x-y for x,y in zip(a,b,strict=True)]
def basis(a):
    if not isinstance(a,list) or len(a)!=3: raise ValueError("basis shape")
    p,q,r=map(vec,a)
    det=dot(p,[q[1]*r[2]-q[2]*r[1],q[2]*r[0]-q[0]*r[2],q[0]*r[1]-q[1]*r[0]])
    if abs(det-1)>1e-8 or any(abs(dot(u,v)-int(i==j))>1e-8 for i,u in enumerate(a) for j,v in enumerate(a)):
        raise ValueError("not a right-handed orthonormal basis")
    return a

def decode(d, fault='none'):
    if d['schema']!='rb2.v1' or d['units']!=['mm','deg/s']: raise ValueError("unsupported contract")
    R=basis(d['R_WB']); S=basis(d['R_BS'])
    p,h=map(vec,[d['foot_W_mm'],d['base_W_mm']])
    relative=p if fault=='point' else sub(p,h)
    foot=mul(R if fault=='transpose' else tr(R),relative)
    w=mul(S,vec(d['gyro_S_deg_s']))
    return [v*(1 if fault=='scale' else .001) for v in foot]+[math.radians(v) for v in w]

def run(fault='none'):
    fixture=json.loads((ROOT/'poses.json').read_text())
    worst=0
    for d in fixture:
        got=decode(d,fault); ref=d['expected_B_m_rad_s']
        e=[abs(a-b) for a,b in zip(got,ref,strict=True)]
        print(d['id'], 'foot_B_m:',*(f'{v:.5f}' for v in got[:3]),'gyro_B_rad_s:',*(f'{v:.5f}' for v in got[3:]),'PASS' if max(e)<1e-8 else 'FAIL')
        worst=max(worst,max(e))
    return int(worst>=1e-8)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--fault',choices=['none','point','transpose','scale'],default='none')
    raise SystemExit(run(p.parse_args().fault))
