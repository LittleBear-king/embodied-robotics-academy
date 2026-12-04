"""A paper single-owner priority ledger, never operates a real lock."""
from itertools import permutations, product
import sys


def unfold(base, rows):
    pending = {}
    result = []
    for op, lock, prio in rows:
        if op == "acquire":
            if lock in pending:
                raise ValueError("duplicate hold")
            pending[lock] = None
        elif op == "wait":
            if lock not in pending or pending[lock] is not None:
                raise ValueError("invalid wait")
            pending[lock] = prio
        elif op == "withdraw":
            if pending.get(lock) != prio or prio is None:
                raise ValueError("invalid withdrawal")
            pending[lock] = None
        elif op == "release":
            del pending[lock]
        else:
            raise ValueError("unsupported event")
        result.append(max([base]+[p for p in pending.values() if p is not None]))
    return result


def from_intervals(base, rows):
    spans = []
    for start,(op, lock, prio) in enumerate(rows):
        if op != "wait":
            continue
        end = next((j for j,(e,k,p) in enumerate(rows[start+1:], start+1)
                    if k == lock and (e == "release" or (e == "withdraw" and p == prio))),
                   len(rows))
        spans.append((start,end,prio))
    return [max([base]+[p for s,e,p in spans if s <= i < e]) for i in range(len(rows))]


def check(a,b):
    if a != b:
        raise AssertionError((a,b))


def main():
    start = (("acquire","A",None),("acquire","B",None),("wait","A",7),("wait","B",5))
    a = start+(("release","A",None),("release","B",None))
    b = start+(("release","B",None),("release","A",None))
    c = start+(("withdraw","A",7),("wait","A",6),("release","A",None),("release","B",None))
    for rows, expected in ((a,[1,1,7,7,5,1]),(b,[1,1,7,7,7,1]),(c,[1,1,7,7,5,6,5,1])):
        check(unfold(1,rows),expected)
        check(from_intervals(1,rows),expected)
    n = 0
    for base,p,q,wait_order,end_order,kinds in product(range(1,5),range(1,6),range(1,6),
            tuple(permutations(range(2))),tuple(permutations(range(2))),product(("withdraw","release"),repeat=2)):
        names = ("A","B")
        ps = (p,q)
        rows = [("acquire",name,None) for name in names]
        rows.extend(("wait",names[i],ps[i]) for i in wait_order)
        rows.extend((kinds[i],names[i],ps[i] if kinds[i]=="withdraw" else None) for i in end_order)
        rows.extend(("release",names[i],None) for i in end_order if kinds[i]=="withdraw")
        check(unfold(base,rows),from_intervals(base,rows))
        n+=1
    print(f"3 fixed histories; {n} independent comparisons")
    if "report" in sys.argv:
        for rows in (a,b,c):
            print(*unfold(1,rows))


if __name__ == "__main__":
    main()
