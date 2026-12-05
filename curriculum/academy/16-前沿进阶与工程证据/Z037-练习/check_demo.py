import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def inv(q):
    (a,b),(c,d)=q
    den=a*d-b*c
    return ((d/den,-b/den),(-c/den,a/den))


def mul(a,b):
    return tuple(tuple(sum(x*y for x,y in zip(row,col)) for col in zip(*b)) for row in a)


def power(a,n):
    acc=((1,0),(0,1))
    while n:
        if n%2:
            acc=mul(acc,a)
        a=mul(a,a)
        n//=2
    return acc


def location(a):
    (w,x),(y,z)=a
    tr=w+z
    det=w*z-x*y
    disc=tr*tr-4*det
    if disc<0:
        diff=det-1
    elif abs(tr)>2:
        return 'grow'
    else:
        diff=disc-(2-abs(tr))**2
    return 'grow' if diff>0 else 'edge' if diff==0 else 'decay'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('report',type=Path)
    r=json.loads(p.parse_args().report.read_text(encoding='utf-8'))
    require(set(r)==set('model first sample spectra terminal energies'.split()) and
            r['model']=='paper-contact-branch-v1','schema')
    require(r['first']==[['1','-2','4'],['0','-2','2'],['3/5','-4/5','26/25'],
                         ['1','-2','4'],['0','-2','2'],['1/2','-1','1']],'manual step')
    require([r['sample'][i][0] for i in (1,5,9)]==['decay','edge','grow']
            and r['sample'][9][1]=='decay' and r['sample'][7][0]=='grow'
            and r['sample'][13][1]=='grow','manual location')
    def matrices(m,k,c,h):
        kick=((F(1),F(0)),(-h*k/m,1-h*c/m))
        drift=((F(1),h),(F(0),F(1)))
        explicit=((F(1),h),kick[1])
        implicit=inv(((F(1),-h),(h*k/m,1+h*c/m)))
        return explicit,mul(drift,kick),implicit
    require(r['sample']==[[location(a) for a in matrices(1,4,c,h)]
                           for h,c in product((F(1,8),F(1,4),F(1,2),F(1)),(0,1,2,9))],
            'independent sample')
    spect=[]; term=[]; dissip=[]
    for m,k,c,h in product(range(1,4),range(1,6),range(9),(F(1,8),F(1,4),F(1,2),F(1))):
        allmat=matrices(m,k,c,h)
        for a in allmat:
            spect.append(location(a))
            if h<1:
                q=mul(power(a,int(1/h)),((1,),(-F(1,2),)))
                term.append([str(q[0][0]),str(q[1][0])])
        for x,v in product((F(-1),F(0),F(1)),repeat=2):
            ((u,),(w,))=mul(allmat[-1],((x,),(v,)))
            loss=h*c*w*w+(m*(w-v)**2+k*(u-x)**2)/2
            dissip.append(str(-loss))
    require(r['spectra']==spect,'independent spectral radius')
    require(r['terminal']==term,'independent exponentiation')
    require(r['energies']==dissip,'independent numerical dissipation identity')
    print(f'Z037 PASS: 6 hand steps, 16 spectral cards, {len(spect)} root classes, '
          f'{len(term)} fixed-horizon states, {len(dissip)} energy identities')


if __name__=='__main__':
    main()
