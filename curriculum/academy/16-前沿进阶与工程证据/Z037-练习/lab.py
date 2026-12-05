import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

MODES=('forward','semi','backward')


def step(mode,m,k,c,h,x,v):
    if mode=='backward':
        w=(m*v-h*k*x)/(m+h*c+h*h*k)
    else:
        w=v-h*(k*x+c*v)/m
    return x+h*(v if mode=='forward' else w),w


def energy(m,k,x,v):
    return (m*v*v+k*x*x)/2


def spectral(mode,m,k,c,h):
    b,d=h*c/m,h*h*k/m
    if mode=='backward':
        return 'decay'
    tr=2-b-(d if mode=='semi' else 0)
    det=1-b+(d if mode=='forward' else 0)
    terms=(1-tr+det,1+tr+det,1-det)
    return 'grow' if min(terms)<0 else 'edge' if min(terms)==0 else 'decay'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    out=p.parse_args().out
    first=[]
    for c in (1,0):
        for mode in MODES:
            x,v=step(mode,F(1),4,c,F(1,2),F(1),F(0))
            first.append(list(map(str,(x,v,energy(1,4,x,v)))))
    sample=[]
    for h in (F(1,8),F(1,4),F(1,2),F(1)):
        for c in (0,1,2,9):
            sample.append([spectral(mode,1,4,c,h) for mode in MODES])
    spectra=[]
    terminal=[]
    energies=[]
    for m,k,c,h in product(range(1,4),range(1,6),range(9),(F(1,8),F(1,4),F(1,2),F(1))):
        for mode in MODES:
            spectra.append(spectral(mode,m,k,c,h))
            if h<1:
                x,v=F(1),F(-1,2)
                for _ in range(int(1/h)):
                    x,v=step(mode,m,k,c,h,x,v)
                terminal.append([str(x),str(v)])
        for a,b in product((F(-1),F(0),F(1)),repeat=2):
            x,v=step('backward',m,k,c,h,a,b)
            d=energy(m,k,x,v)-energy(m,k,a,b)
            energies.append(str(d))
    out.mkdir()
    data=dict(model='paper-contact-branch-v1',first=first,sample=sample,spectra=spectra,
              terminal=terminal,energies=energies)
    (out/'report.json').write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
