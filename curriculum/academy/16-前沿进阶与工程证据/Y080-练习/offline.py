"""Paper evidence only. Optional replay of exact already-approved exercises."""
import argparse
import hashlib
import subprocess
import sys
from itertools import product
from pathlib import Path

FILES=(
 ('Y071-练习/fixture.py','0ce127198dd12def4eb55fccbc9a6e5d0ff47cdbb737d1046ce2da2a653ce5e4'),
 ('Y072-练习/quant.py','cf8eb31772f5a7ceeb59c69b9c395ed9373660207f8ee24eb27feff5d366a4f2'),
 ('Y073-练习/shape.py','59f24f227acbf8af00704d44e1cdac9e6fb9ce4a82659314eccfed8dcd966ef3'),
 ('Y075-练习/stamps.py','7670afe72432cb4ebbe68a2fa9db4278430be2dc184ac2281754ebd7463922d7'),
 ('Y078-练习/epoch.py','e14ccadd9c68459adf1ea82a0b2f754affa3634c158420cfcbd120201d3ac98e'),
 ('Y079-练习/cancel.py','f7d786feb2adc8f9458df2c9fb103ae42e7228e253a6794ed09db8a5b860ba2d'),
)
CELLS=('input','score','time','state')
# tuples: required claim cell, artifact edition, evidence role, polarity
TOKENS=(('input','v1','review',True),('input','v1','review',False),
        ('score','v1','review',True),('time','v1','review',True),
        ('state','v1','review',True),('state','v2','review',True),
        ('state','v1','development',True))

def must(ok,detail):
    if not ok:
        raise RuntimeError(detail)

def direct(events):
    masks={c:0 for c in CELLS}
    for c,v,role,pol in events:
        if v=='v1' and role=='review':
            masks[c]|=1 if pol else 2
    return tuple(('MISSING','SUPPORTED','CONTRADICTED','CONFLICT')[masks[c]]
                 for c in CELLS)

def oracle(events):
    out=[]
    for c in CELLS:
        group={v for cell,edition,role,v in events
               if (cell,edition,role)==(c,'v1','review')}
        out.append('MISSING' if not group else 'CONFLICT' if len(group)>1
                   else 'SUPPORTED' if group=={True} else 'CONTRADICTED')
    return tuple(out)

def summary(labels):
    if 'CONFLICT' in labels:
        return 'REVIEW_CONFLICT'
    if 'CONTRADICTED' in labels:
        return 'PAPER_REJECTED'
    if 'MISSING' in labels:
        return 'INCOMPLETE'
    return 'OFFLINE_PAPER_ONLY'

def replay(route):
    staged=[]
    for name,digest in FILES:
        payload=(route/name).read_bytes()
        must(hashlib.sha256(payload).hexdigest()==digest,'digest '+name)
        staged.append((name,payload))
    report=[]
    for name,payload in staged:
        a,b=(subprocess.run([sys.executable,m,'-'],input=payload,
                            capture_output=True,check=True).stdout
             for m in ('-IB','-IOB'))
        must(a and a==b,name)
        report.append(name+' verified+two-mode PASS')
    return report

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--route-dir',type=Path)
    args=ap.parse_args()
    extra=replay(args.route_dir) if args.route_dir is not None else []
    t=TOKENS
    anchors=(tuple(t[i] for i in (0,2,3,4)),tuple(t[i] for i in (0,2,3,5,6)),
             tuple(t[i] for i in (1,2,3,4)),tuple(t[i] for i in (0,1,2,3,4)))
    check=tuple(summary(direct(x)) for x in anchors)
    must(check==('OFFLINE_PAPER_ONLY','INCOMPLETE','PAPER_REJECTED','REVIEW_CONFLICT'),check)
    n=0
    for size in range(6):
        for e in product(TOKENS,repeat=size):
            got=direct(e)
            must(got==oracle(e) and got==direct(e[::-1]),e)
            n+=1
    must(n==19608,n)
    print('offline-paper-only / incomplete / rejected / conflict; no real deployment')
    print(f'independent evidence-matrix checks={n}')
    for line in extra:
        print(line)
if __name__=='__main__':
    main()
