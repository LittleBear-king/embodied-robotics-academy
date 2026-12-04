"""SYNTHETIC ONLY. Offline application-attempt accounting, not a retry client."""
from itertools import product

PLAN = {"A": (0, 5), "B": (1, 6), "C": (2, 7), "D": (3, 8)}
# task, ordinal, local send audit, peer admission, peer decision, client visible response
BASE = (("A",1,0,1,3,4), ("B",1,1,2,4,5), ("C",1,2,3,None,None))
RETRY = (("A",1,0,1,3,6), ("B",1,1,2,4,None), ("C",1,2,3,None,None),
         ("A",2,4,5,6,7), ("B",2,5,6,7,8), ("C",2,6,7,None,None))


def check(got, want):
    if got != want:
        raise AssertionError((got,want))


def analyze(rows, window, plan=PLAN):
    if len({r[:2] for r in rows}) != len(rows):
        raise ValueError("duplicate attempt identity")
    for t,n,s,p,d,v in rows:
        if (t not in plan or n < 1 or s < plan[t][0] or
            p is not None and p < s or d is not None and (p is None or d < p)
            or v is not None and (d is None or v < d)):
            raise ValueError("invalid offline causal record")
    visible = [(t,n,s,p,d,v) for t,n,s,p,d,v in rows if s <= window]
    commits, observed = {}, {}
    for t,n,s,p,d,v in visible:
        if d is not None and d <= window:
            commits[t] = min(d, commits.get(t,d))
        if v is not None and v <= window:
            observed[t] = min(v, observed.get(t,v))
    return (len(visible), len({r[0] for r in visible}),
            sum(p is not None and p <= window and (d is None or window < d)
                for _,_,_,p,d,_ in visible),
            len(commits),sum(d <= plan[t][1] for t,d in commits.items()),
            len(observed),sum(v <= plan[t][1] for t,v in observed.items()))


def paper(rows, window, plan):
    sends, inbox = [], []
    decided, committed, seen = [], {}, {}
    for tick in range(window+1):
        for t,n,s,p,d,v in rows:
            if s == tick:
                sends.append((t,n))
            if p == tick:
                inbox.append((t,n))
            if d == tick:
                decided.append((t,n))
                if t not in committed:
                    committed[t] = tick
            if v == tick and t not in seen:
                seen[t] = tick
    return (len(sends),len({t for t,n in sends}),len(set(inbox)-set(decided)),
            len(committed),len({t for t in committed if committed[t] <= plan[t][1]}),
            len(seen),len({t for t in seen if seen[t] <= plan[t][1]}))


def main():
    fixed = [
        (analyze(BASE,8),(3,3,1,2,2,2,2)),
        (analyze(RETRY,8),(6,3,2,2,2,2,0)),
        (analyze(RETRY,4),(4,3,1,2,2,0,0)),
        (analyze(RETRY,6),(6,3,2,2,2,1,0)),
        (analyze(RETRY,8),analyze(tuple(reversed(RETRY)),8)),
        (analyze((),8),(0,0,0,0,0,0,0)),
        (analyze((("A",1,0,1,5,5),),5),(1,1,0,1,1,1,1)),
        (analyze((("A",1,0,1,5,5),),4),(1,1,1,0,0,0,0)),
    ]
    for got,want in fixed:
        check(got,want)
    for bad in (RETRY+RETRY[:1],(("X",1,0,1,2,3),),(("A",1,0,3,2,3),)):
        try:
            analyze(bad,8)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)
    alternative = (None,(0,None,None,None),(0,0,None,None),(0,0,0,0),
                   (0,1,2,None),(1,1,2,3),(1,2,3,4))
    n = 0
    plan = {"A": (0,2), "B": (0,3)}
    for modes in product(alternative, repeat=4):
        rows = tuple((t,k,*m) for (t,k),m in zip(product(plan,(1,2)),modes)
                     if m is not None)
        for w in range(5):
            check(analyze(rows,w,plan),paper(rows,w,plan))
            n += 1
    check(n,12005)
    for name,rows in (("baseline",BASE),("repeated",RETRY)):
        print(name,"SYNTHETIC ONLY: task attempt client-send peer-in peer-decision client-response")
        for row in rows:
            print(*row)
        for w in (4,6,8):
            print("through", w, "(attempts tasks peer-pending committed on-time client-seen on-time):",
                  analyze(rows,w))
    print(f"{len(fixed)+3} fixed + {n} independent discrete histories passed")


if __name__ == "__main__":
    main()
