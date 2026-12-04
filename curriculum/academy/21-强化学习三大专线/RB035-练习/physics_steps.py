from dataclasses import dataclass,replace
from itertools import product
import sys
import unittest

@dataclass(frozen=True)
class Ticket:
    action:int
    seq:int
    epoch:int=2
    version:str="steps-paper-v1"
    units:tuple=("mm/paper-tick","ms")

@dataclass(frozen=True)
class State:
    tick:int=0
    x:int=0
    next_seq:int=0
    done:bool=False

def advance(state,ticket,repeat=3,horizon=10,goal=6):
    if (type(repeat) is not int or repeat<=0
            or type(horizon) is not int or horizon<=0 or type(goal) is not int or goal<=0
            or ticket.version!="steps-paper-v1" or ticket.units!=("mm/paper-tick","ms")
            or type(ticket.epoch) is not int or ticket.epoch!=2
            or type(ticket.action) is not int or not -2<=ticket.action<=2
            or type(ticket.seq) is not int or ticket.seq!=state.next_seq):
        return "INVALID",state,(),None,False,False
    if state.done or state.tick>=horizon or state.x>=goal:
        return "CLOSED",state,(),None,False,False
    t,x=state.tick,state.x
    ledger=[]
    terminated=truncated=False
    for _ in range(repeat):
        t+=1
        x+=ticket.action
        reward=x # score units are arbitrary; not displacement or duration
        terminated=x>=goal
        truncated=t>=horizon and not terminated
        ledger.append((t,ticket.seq,ticket.action,x,reward))
        if terminated or truncated:
            break
    return ("STEP",State(t,x,state.next_seq+1,terminated or truncated),
            tuple(ledger),sum(v[-1] for v in ledger),terminated,truncated)

def scenario(actions,repeat=3,horizon=10,goal=6):
    s=State()
    results=[]
    for i,a in enumerate(actions):
        result=advance(s,Ticket(a,i),repeat,horizon,goal)
        results.append(result)
        s=result[1]
    return tuple(results)

class Checks(unittest.TestCase):
    def test_nominal(self):
        x,y,z=scenario((1,1,-2))
        self.assertEqual(x[1:],(State(3,3,1),((1,0,1,1,1),(2,0,1,2,2),(3,0,1,3,3)),6,False,False))
        self.assertEqual(y[1:],(State(6,6,2,True),((4,1,1,4,4),(5,1,1,5,5),(6,1,1,6,6)),15,True,False))
        self.assertEqual(z[:3],("CLOSED",y[1],()))

    def test_same_end_different_accounting(self):
        a=scenario((1,1),3)[-1]
        b=scenario((1,1,1),2)[-1]
        self.assertEqual((a[1].tick,a[1].x),(b[1].tick,b[1].x))
        self.assertEqual((a[1].next_seq,b[1].next_seq,a[3],b[3]),(2,3,15,11))
        self.assertEqual(sum(i[3] for i in scenario((1,1),3)),21)
        self.assertEqual(sum(i[3] for i in scenario((1,1,1),2)),21)

    def test_early_stop(self):
        s=State(4,4)
        self.assertEqual(advance(s,Ticket(2,0))[1:],(State(5,6,1,True),((5,0,2,6,6),),6,True,False))
        self.assertEqual(advance(s,Ticket(0,0),3,5,6)[4:],(False,True))
        self.assertEqual(advance(s,Ticket(2,0),3,5,6)[4:],(True,False))

    def test_invalid(self):
        p=Ticket(0,0)
        for kw in (dict(action=True),dict(action=3),dict(seq=1),dict(units=("m/s","s")),
                   dict(version="old"),dict(epoch=1)):
            self.assertEqual(advance(State(),replace(p,**kw)),("INVALID",State(),(),None,False,False))
        self.assertEqual(advance(State(),p,repeat=0)[0],"INVALID")

    def test_zero_and_signed(self):
        zero=advance(State(),Ticket(0,0))
        self.assertEqual((zero[1].tick,zero[1].x,zero[3]),(3,0,0))
        back=advance(State(),Ticket(-1,0))
        self.assertEqual((back[1].x,back[3]),(-3,-6))

    def test_grid(self):
        n=0
        for a,k,h,g in product(range(-2,3),range(1,6),range(1,8),range(1,8)):
            hit=((g+a-1)//a if a>0 else h+1)
            elapsed=min(k,h,hit)
            terminated=elapsed==hit
            truncated=elapsed==h and not terminated
            got=advance(State(),Ticket(a,0),k,h,g)
            self.assertEqual(got[1],State(elapsed,a*elapsed,1,terminated or truncated))
            self.assertEqual(got[3:],(a*elapsed*(elapsed+1)//2,terminated,truncated))
            self.assertEqual([r[0] for r in got[2]],list(range(1,elapsed+1)))
            n+=1
        self.assertEqual(n,1225)

def report():
    print("steps-paper-v1; toy tick=2 virtual ms; displacement=mm; scores synthetic; physical=UNVERIFIED")
    for key,actions,k,h in (("repeat-3",(1,1),3,10),("repeat-2",(1,1,1),2,10),
                             ("early-hit",(2,),5,10),("early-cut",(1,),5,2),
                             ("hit-and-cut",(2,),5,3)):
        print(key,*scenario(actions,k,h))
    print("grid=1225; tuple=status,state,ledger,score,terminated,truncated")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
