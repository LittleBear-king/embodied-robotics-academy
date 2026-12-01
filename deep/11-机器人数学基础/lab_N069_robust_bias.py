"""Exact synthetic offset estimation and robust-loss counterexamples."""
from fractions import Fraction as F

DATA=tuple(map(F,[-1,0,0,1,20]))
CLEAN=DATA[:-1]

def quad(data,x):return sum((x-y)**2/2 for y in data)
def abs_loss(data,x):return sum(abs(x-y) for y in data)
def huber_one(r,d=F(1)):
    return r*r/2 if abs(r)<=d else d*(abs(r)-d/2)
def huber(data,x,d=F(1)):return sum(huber_one(x-y,d) for y in data)
def score(data,x,d=F(1)):return sum(max(-d,min(x-y,d)) for y in data)

def run():
    mean=sum(DATA)/len(DATA)
    median=sorted(DATA)[len(DATA)//2]
    assert mean==4 and median==0 and sum(CLEAN)/len(CLEAN)==0
    for q in [F(-1),F(0),F(1,3),F(5),F(100)]:
        assert quad(DATA,q)-quad(DATA,mean)==F(5,2)*(q-mean)**2
        assert abs_loss(DATA,q)>=abs_loss(DATA,median)
    print("PASS Gaussian location and Laplace location exact independent oracles")
    est=F(1,3)
    assert score(DATA,est)==0
    for x in [F(1,12),F(1,4),F(4,5)]:
        assert score(DATA,x)==3*x-1
        h=F(1,100)
        assert (huber(DATA,x+h)-huber(DATA,x-h))/(2*h)==score(DATA,x)
    grid=[F(k,60) for k in range(-120,121)]
    assert min(grid,key=lambda x:huber(DATA,x))==est
    assert huber(DATA,est)==F(61,3)
    print("PASS Huber stationary point, local slope and direct objective grid")
    for n in [20,200,2000]:
        d=CLEAN+(F(n),)
        assert sum(d)/5==F(n,5)
        assert score(d,est)==0 and sorted(d)[2]==0
    print("PASS increasing one tail magnitude affects quadratic fit but not clipped score")
    assert score(DATA,mean,F(30))==0
    assert all(huber_one(r,F(30))==r*r/2 for r in [F(-16),F(5)])
    mm=[F(-1),F(1)]
    assert abs_loss(mm,F(-1))==abs_loss(mm,F(0))==abs_loss(mm,F(1))==2
    print("PASS threshold determines robustness and a median interval may be nonunique")
    majority=(F(-1),F(0),F(10),F(10),F(10))
    assert sorted(majority)[2]==10 and score(majority,F(28,3))==0
    assert score(tuple(-v for v in DATA),-est)==0
    print("PASS a contaminated majority can shift even bounded-score estimators")
    shift,scale=F(10),F(100)
    changed=tuple(shift+scale*y for y in DATA)
    transformed=shift+scale*est
    assert score(changed,transformed,scale)==0
    assert score(changed,transformed,F(1))!=0
    print("PASS units scale both residual and clipping threshold")
if __name__=="__main__":
    run()

