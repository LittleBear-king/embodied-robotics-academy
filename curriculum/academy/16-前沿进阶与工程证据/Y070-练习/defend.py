"""Synthetic paper claims. Optional replay of five exact reviewed course files."""
import argparse
import hashlib
import subprocess
import sys
from itertools import product
from pathlib import Path

FILES=(
 ('Y061-练习/freeze.py','5bd42163da3c2eb2173d9a8af76baa5dfefd36f3966aefaffd42f2ba40209e19'),
 ('Y063-练习/budget.py','260c56327035b36194919439219e98b63f93b14e70cbc4257fc4dc3f017bb83a'),
 ('Y064-练习/select.py','1f15a1ed0fd6a615c5d817479227e8a34dc1277d64ff752aa562f331c620e021'),
 ('Y067-练习/novel.py','54f41051c77c4e6ea260983e2cdb640020ae113f0c805b42effe8cd8a6f6bd28'),
 ('Y069-练习/retain.py','00ea98d5591e830a73b37d266542101e2552206107158f3eb377583969bc06e1'),
)

# Local review only, not any system approval:
# compatible identity, source separation, cost, prior obligations, independent check.
PAPER=(('Alpha',(True,True,True,True,True)),
       ('Beta',(True,True,True,False,None)),
       ('Gamma',(True,None,True,True,True)),
       ('Delta',(True,True,False,True,True)))

def must(ok,info):
    if not ok:
        raise RuntimeError(info)

def gate(states):
    if False in states:
        return 'CONTRADICTED'
    if None in states:
        return 'INCOMPLETE'
    return 'SUPPORTED_IN_PAPER'

def worlds(states):
    possible={all(w) for w in product(
        *((False,True) if x is None else (x,) for x in states))}
    return {frozenset({False}):'CONTRADICTED',
            frozenset({True}):'SUPPORTED_IN_PAPER',
            frozenset({False,True}):'INCOMPLETE'}[frozenset(possible)]

def replay(route):
    # Verify all fixed scripts before launching any. Execute captured verified
    # bytes, not a reopened path. Do not scan or run arbitrary files.
    approved=[]
    for name,digest in FILES:
        payload=(route/name).read_bytes()
        must(hashlib.sha256(payload).hexdigest()==digest,'digest:'+name)
        approved.append((name,payload))
    result=[]
    for name,payload in approved:
        outs=[subprocess.run([sys.executable,mode,'-'],input=payload,
                             capture_output=True,check=True).stdout
              for mode in ('-IB','-IOB')]
        must(outs[0]==outs[1] and bool(outs[0]),name)
        result.append(name+' hash+two-mode PASS')
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--route-dir',type=Path,
                        help='optional parent directory of the five course exercises')
    args=parser.parse_args()
    out=replay(args.route_dir) if args.route_dir is not None else []
    verdicts=tuple((case,gate(values)) for case,values in PAPER)
    must(verdicts==(('Alpha','SUPPORTED_IN_PAPER'),('Beta','CONTRADICTED'),
                   ('Gamma','INCOMPLETE'),('Delta','CONTRADICTED')),verdicts)
    counts={}
    for states in product((False,None,True),repeat=5):
        v=gate(states)
        must(v==worlds(states),states)
        counts[v]=counts.get(v,0)+1
    must(counts=={'CONTRADICTED':211,'INCOMPLETE':31,'SUPPORTED_IN_PAPER':1},counts)
    print('5-gate states: supported 1, incomplete 31, contradicted 211')
    for case,v in verdicts:
        print(case,v)
    for line in out:
        print(line)

if __name__=='__main__':
    main()
