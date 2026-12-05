from fractions import Fraction as F
from pathlib import Path
import json

def replay(card, *, back=0, kp=F(1,2), ki=F(1), gate=(-1,1)):
    back,kp,ki,lo,hi=map(F,(back,kp,ki,*gate))
    if back<0 or hi<=lo:
        raise ValueError('contract')
    I=F(0)
    for idx,(e,h) in enumerate(card):
        e,h=F(e),F(h)
        if h<=0: raise ValueError('known positive duration required')
        v=kp*e+I
        a=min(hi,max(lo,v))
        n=I+h*(ki*e+back*(a-v))
        yield idx,e,h,I,v,a,a-v,n
        I=n

def first_release(rows,start,upper=1):
    return next((i for i,e,h,I,v,a,d,n in rows if i>=start and a<upper),None)

if __name__=='__main__':
    book=json.loads(Path(__file__).with_name('cases.json').read_text())
    card=[(e,h) for n,e,h in book['segments'] for _ in range(n)]
    both=[list(replay(card,back=k)) for k in (0,F(1,2))]
    print('k,error,raw_plain,limited_plain,I_plain,raw_back,limited_back,I_back')
    for p,q in zip(*both):
        print(','.join(map(str,(p[0],p[1],p[4],p[5],p[3],q[4],q[5],q[3]))))
    print('release:',*(first_release(r,book['reverse']) for r in both))
