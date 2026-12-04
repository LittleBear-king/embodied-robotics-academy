"""Exact residual and error checks on declared synthetic operators."""
from fractions import Fraction as F

G={'a':(0,'b'),'b':(0,'c'),'c':(8,'t'),'t':None}
OPT={'a':F(2),'b':F(4),'c':F(8),'t':F()}

def norm(a,b):
    if not a or set(a)!=set(b): raise ValueError('coverage')
    return max(abs(v-b[k]) for k,v in a.items())

def bound(residual,gamma):
    if not 0<=gamma<1 or residual<0: raise ValueError('bound domain')
    return residual/(1-gamma)

def backup(v,gamma=F(1,2)):
    if set(v)!=set(G): raise ValueError('coverage')
    if v['t']!=0: raise ValueError('terminal')
    return {s:F(e[0])+gamma*v[e[1]] if e else F() for s,e in G.items()}

def main():
    small=F(1,100)
    assert bound(small,F(99,100))==1  # T(v)=1/100+(99/100)v, v=0, fixed point 1.
    v=dict.fromkeys(G,F())
    zero=v.copy()
    v=backup(v)
    v2=backup(v)
    assert (norm(zero,v),norm(v,v2),norm(v2,backup(v2)))==(8,4,2)
    assert norm(v,OPT)==4 and abs(v['a']-v2['a'])==0
    assert norm(v2,OPT)==2 <= bound(norm(v2,backup(v2)),F(1,2))
    assert backup(OPT)==OPT
    for fn,why in [(lambda:norm({'a':0},OPT),'coverage'),
                   (lambda:bound(small,F(1)),'bound domain'),
                   (lambda:backup({**OPT,'t':1}),'terminal')]:
        try: fn()
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    print('residual 1/100 can mean error 1; chain residuals 8,4,2; unchanged A hides error 4 elsewhere; 3 rejects passed')
if __name__=='__main__': main()
