"""SYNTHETIC ONLY. Three finite paper queues; no system/network activity."""
from itertools import product

CAPS = (3, 3, 2)
OFFER = (1,) * 12 + (0,) * 8
FAST = (1,) * len(OFFER)
SLOW = (1,) * 3 + (0,) * 9 + (1,) * 8


def check(got, expected):
    if got != expected:
        raise AssertionError((got, expected))


def step(q, caps, offer, serve):
    a, k, r = q
    done = min(r, serve)
    r -= done
    bridge = min(k, caps[2]-r, 1)
    k, r = k-bridge, r+bridge
    accept = min(a, caps[1]-k, 1)
    a, k = a-accept, k+accept
    admit = min(offer, caps[0]-a)
    a += admit
    return (a,k,r), (done,bridge,accept,admit,offer-admit)


def label_step(q, caps, offer, serve):
    a, k, r = [list(range(q[2]+q[1], sum(q))),
               list(range(q[2], q[2]+q[1])), list(range(q[2]))]
    finished = []
    for _ in range(serve):
        if not r:
            break
        finished.append(r.pop(0))
    bridge = accept = admit = 0
    if k and len(r) < caps[2]:
        r.append(k.pop(0))
        bridge = 1
    if a and len(k) < caps[1]:
        k.append(a.pop(0))
        accept = 1
    for label in range(sum(q), sum(q)+offer):
        if len(a) == caps[0]:
            break
        a.append(label)
        admit += 1
    check(finished+r+k+a, list(range(sum(q)+admit)))
    return (len(a),len(k),len(r)), (len(finished),bridge,accept,admit,offer-admit)


def trace(serve):
    q = (0,0,0)
    out = []
    for t, (asked, ready) in enumerate(zip(OFFER, serve, strict=True)):
        after, move = step(q,CAPS,asked,ready)
        check((after,move),label_step(q,CAPS,asked,ready))
        out.append((t,asked,ready,q,move,after))
        q = after
    return out


def totals(rows):
    return tuple(map(sum, zip(*(r[4] for r in rows))))


def main():
    f, s = trace(FAST), trace(SLOW)
    fixed = [
        (f[:3],s[:3]),
        (s[3][-1],(1,1,2)), (s[4][-1],(1,2,2)),
        (s[5][-1],(1,3,2)), (s[6][-1],(2,3,2)),
        (s[7][-1],(3,3,2)), (s[8][4],(0,0,0,0,1)),
        (s[12][4],(1,1,1,0,0)),
        (totals(f[:12]),(9,10,11,12,0)),
        (totals(s[:12]),(0,2,5,8,4)),
        (f[11][-1],(1,1,1)), (s[11][-1],(3,3,2)),
        (s[19][-1],(0,0,0)), (f[19][-1],(0,0,0)),
        (totals(s),(8,8,8,8,4)), (totals(f),(12,12,12,12,0)),
    ]
    for got,want in fixed:
        check(got,want)
    n = 0
    for caps in product(range(4), repeat=3):
        for q in product(*(range(c+1) for c in caps)):
            for offer,serve in product(range(4), repeat=2):
                after, moves = step(q,caps,offer,serve)
                check((after,moves),label_step(q,caps,offer,serve))
                check(sum(after)-sum(q),moves[3]-moves[0])
                n += 1
    check(n,16000)
    print("SYNTHETIC ONLY: t offered service | A(admit,accept,after_app,after_kernel) B(bridge,done,after_kernel) outside")
    for name,rows in (("fast",f),("slow",s)):
        print(name)
        for t,asked,ready,_,(done,bridge,accept,admit,outside),(a,k,r) in rows:
            print(t,asked,ready,"| A",admit,accept,a,k,"B",bridge,done,r,"outside",outside)
        print("sum active / whole (done bridge accept admit outside):",totals(rows[:12]),totals(rows))
    print(f"{len(fixed)} fixed + {n} independent contrasts passed")


if __name__ == "__main__":
    main()
