"""Exact paper quantization. No device/model/backend or external inputs."""
from fractions import Fraction as Q
from itertools import product

LOW,HIGH=-4,3

def must(ok,where):
    if not ok:
        raise RuntimeError(where)

def encode(x,s,z):
    q=round(x/s)+z
    return min(HIGH,max(LOW,q))

def nearest(x,s,z):
    return min(range(LOW,HIGH+1),
               key=lambda q:(abs(s*(q-z)-x),(q-z)%2))

def dot(x,y):
    return sum(a*b for a,b in zip(x,y))

def main():
    x=(Q(1,8),Q(7,8),Q(-3,8))
    w=(Q(3,8),Q(-1,2),Q(1,8))
    s,z=Q(1,4),1
    a,b=(tuple(encode(v,s,z) for v in r) for r in (x,w))
    ah,bh=(tuple(s*(v-z) for v in r) for r in (a,b))
    ref=dot(x,w); got=dot(ah,bh)
    xc=tuple(i-j for i,j in zip(ah,x))
    wc=tuple(i-j for i,j in zip(bh,w))
    induced=(dot(xc,w),dot(x,wc),dot(xc,wc))
    must((a,b)==((1,3,-1),(3,-1,1)),'codes')
    must((ref,got,dot(a,b)*s*s)==(Q(-7,16),Q(-1,4),Q(-1,16)),'scores')
    must(got-ref==sum(induced)==Q(3,16),'error decomposition')
    must(ref<Q(-1,3)<got,'threshold difference')
    cases=inside=0
    for v,s,z in product(range(-32,33),(Q(1,4),Q(1,2),Q(3,4)),range(-4,4)):
        x0=Q(v,8)
        q=encode(x0,s,z)
        must(q==nearest(x0,s,z),(x0,s,z,q))
        if s*(LOW-z)<=x0<=s*(HIGH-z):
            must(abs(s*(q-z)-x0)<=s/2,(x0,s,z))
            inside+=1
        cases+=1
    must(cases==1560,cases)
    print('codes=(1,3,-1),(3,-1,1); exact=-7/16; decoded=-1/4; wrong zero=-1/16')
    print('error terms='+','.join(map(str,induced))+'; threshold=-1/3 flips')
    print(f'nearest grid checks={cases}; in-grid half-step bounds={inside}')

if __name__=='__main__':
    main()
