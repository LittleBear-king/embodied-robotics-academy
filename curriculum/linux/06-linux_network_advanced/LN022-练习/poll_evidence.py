"""SYNTHETIC ONLY. No IRQs generated, no system or network observations."""
from collections import Counter
from itertools import product


def check(got,want):
    if got != want:
        raise AssertionError((got,want))


def turn(rx,tx,budget):
    done = min(rx,budget)
    if budget == 0:
        return (rx,0,0,tx,"hold_zero")
    state = "hold_exact" if done == budget else "release"
    return rx-done,0,done,tx,state


def oracle(rx,tx,budget):
    waiting=list(range(rx))
    tx_done=[1 for _ in range(tx)]
    served=[]
    permits=set(range(budget))
    while waiting and permits:
        permits.pop()
        served.append(waiting.pop(0))
    state=("hold_zero" if not budget else
           "hold_exact" if not permits else "release")
    return len(waiting),0,len(served),len(tx_done),state


FIXTURE = (
    ("in", 5, 2), ("irq","cpu0",0), ("poll","cpu0",2),
    ("poll","cpu0",0), ("in",1,1), ("poll","cpu0",2),
    ("poll","cpu0",2), ("poll","cpu0",2), ("in",1,0),
    ("irq","cpu1",0), ("poll","cpu1",2),
)


def replay(events):
    rx=tx=0
    owner=False
    lines=[]
    irqs,calls,received,sent,released=(Counter() for _ in range(5))
    for tick,(kind,arg,n) in enumerate(events):
        done_r=done_t=0
        if kind=="in":
            rx+=arg
            tx+=n
        elif kind=="irq":
            if owner or rx+tx==0:
                return "NO_ADMISSIBLE_IRQ"
            irqs[arg]+=1
            owner=True
        elif kind=="poll":
            if not owner:
                return "NO_OWNER"
            rx,tx,done_r,done_t,result=turn(rx,tx,n)
            check((rx,tx,done_r,done_t,result),oracle(rx+done_r,done_t,n))
            calls[arg]+=1
            received[arg]+=done_r
            sent[arg]+=done_t
            if result=="release":
                owner=False
                released[arg]+=1
        else:
            raise ValueError(kind)
        lines.append((tick,kind,arg,n,rx,tx,owner,done_r,done_t))
    return lines,tuple(dict(x) for x in (irqs,calls,received,sent,released))


def main():
    lines,counts=replay(FIXTURE)
    fixed=[
        (lines[2][-5:], (3,0,True,2,2)),
        (lines[3][-5:], (3,0,True,0,0)),
        (lines[4][-5:], (4,1,True,0,0)),
        (lines[6][-5:], (0,0,True,2,0)),
        (lines[7][-5:], (0,0,False,0,0)),
        (lines[10][-5:], (0,0,False,1,0)),
        (counts[0], {"cpu0":1,"cpu1":1}),
        (counts[1], {"cpu0":5,"cpu1":1}),
        (counts[2], {"cpu0":6,"cpu1":1}),
        (counts[3], {"cpu0":3,"cpu1":0}),
        (counts[4], {"cpu0":1,"cpu1":1}),
        (replay((("irq","cpu0",0),)), "NO_ADMISSIBLE_IRQ"),
        (replay(FIXTURE[:2]+(("irq","cpu0",0),)), "NO_ADMISSIBLE_IRQ"),
        (replay(FIXTURE[:1]+(("poll","cpu0",2),)), "NO_OWNER"),
        (turn(3,2,0),(3,0,0,2,"hold_zero")),
        (turn(0,0,0),(0,0,0,0,"hold_zero")),
    ]
    for g,w in fixed:
        check(g,w)
    n=0
    for rx,tx,budget in product(range(10),range(5),range(8)):
        check(turn(rx,tx,budget),oracle(rx,tx,budget))
        n+=1
    check(n,400)
    print("SYNTHETIC ONLY: tick event argument budget/tx-arrival rx-pending tx-pending owner rx-done tx-done")
    for row in lines:
        print(*row)
    print("per CPU: IRQ / poll calls / Rx objects / Tx completion / released",counts)
    print(f"{len(fixed)} fixed + {n} independent token contrasts passed")


if __name__=="__main__":
    main()
