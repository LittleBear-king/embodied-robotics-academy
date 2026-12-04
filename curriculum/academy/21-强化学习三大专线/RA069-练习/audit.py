"""TD3 event-order and target-construction witnesses; exact paper fixtures, not training."""
from fractions import Fraction as F

ETA=F(1,2); TAU=F(1,4); GAMMA=F(9,10)
# An offline critic-learner probe with fixed teacher anchors independent of actors.
ANCHORS=(F(1),F(1,2))
def lerp(old,new,k):
    return (1-k)*old+k*new

def run(n,d,order='post'):
    if not isinstance(d,int) or isinstance(d,bool) or d<1 or n<0 or order not in ('pre','post'):
        raise ValueError('bad schedule')
    b=(F(0),F(0)); actor=F(0)
    tb=b; ta=actor
    rows=[]
    for tick in range(1,n+1):
        old=b
        b=tuple(lerp(x,y,F(1,2)) for x,y in zip(b,ANCHORS))
        used=None
        if tick%d==0:
            used=(old if order=='pre' else b)[0]
            actor=lerp(actor,used,ETA)
            tb=tuple(lerp(x,y,TAU) for x,y in zip(tb,b))
            ta=lerp(ta,actor,TAU)
        rows.append((tick,b,used,actor,tb,ta))
    return rows

def clip(x,a,b):
    return max(a,min(x,b))

def target_action(mu,noise,c):
    if c<0 or not -1<=mu<=1:raise ValueError('bad synthetic support')
    return clip(mu+clip(noise,-c,c),F(-1),F(1))

def critics(a):
    return 3-a*a,2+a*a/2

def target(r,gamma,end,mu=None,noise=None,c=None):
    if not 0<=gamma<=1:raise ValueError('discount')
    if end=='terminal':return r
    if end not in ('continuing','time_limit_with_final_state') or None in (mu,noise,c):
        raise ValueError('next state missing or stop semantics unknown')
    return r+gamma*min(critics(target_action(mu,noise,c)))

def main():
    for d in (1,2,3):
        rows=run(6,d)
        print('period',d,'updates',[t for t,_,u,*_ in rows if u is not None],
              'actor',rows[-1][3],'targets',*rows[-1][4],rows[-1][5])
    print('period 2 post vs pre actors',run(6,2)[-1][3],run(6,2,'pre')[-1][3])
    mu=F(9,10); c=F(1,4); eps=(F(2,5),F(-2,5))
    print('smoothed actions',*[target_action(mu,x,c) for x in eps])
    print('each target',*[target(1,GAMMA,'continuing',mu,x,c) for x in eps])
    print('mean target exact',sum(target(1,GAMMA,'continuing',mu,x,c) for x in eps)/2)
    print('terminal',target(1,GAMMA,'terminal'))
if __name__=='__main__':main()
