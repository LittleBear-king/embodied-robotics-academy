"""DH080: constrained interaction coverage of imaginary paper rows only."""
from collections import defaultdict
from itertools import combinations, product
import numpy as np


COLS = range(4)
STATUS = ("pass", "fail", "blocked")
VERSION = "paper-v1"


def need(ok, why):
    if not ok:
        raise ValueError(why)


def admissible(x):
    a,b,c,d = x
    return a*b <= c and d <= c


def validate(records):
    seen = set()
    for id0,version,x,state in records:
        need(id0 not in seen, "duplicate record")
        seen.add(id0)
        need(version == VERSION, "unknown version")
        need(len(x) == 4 and all(type(v) is int and v in (0,1) for v in x), "invalid shape")
        need(admissible(x), "inadmissible row")
        need(state in STATUS, "unknown status")


def coalitions(k):
    return tuple(combinations(COLS,k))


def project(x, coord):
    return tuple(x[i] for i in coord)


def formal_empty():
    return (set(), set(), set(), set())


def propagate(records, k, domain=None):
    validate(records)
    if domain is None:
        domain = [x for x in product((0,1),repeat=4) if admissible(x)]
    answer = defaultdict(formal_empty)
    for row in domain:
        for coord in coalitions(k):
            answer[(coord,project(row,coord))][0].add(row)
    for id0,_,row,state in records:
        for coord in coalitions(k):
            target = (coord,project(row,coord))
            need(target in answer and row in answer[target][0], "row outside filtered domain")
            answer[target][STATUS.index(state)+1].add(id0)
    return dict(answer)


def invert(records,k, domain=None):
    validate(records)
    bitmap = (np.arange(16,dtype=np.int64)[:,None] >> np.arange(3,-1,-1)) & 1
    aa,bb,cc,dd = bitmap.T
    good = ((cc == 1) | (dd == 0)) & ((cc == 1) | (aa == 0) | (bb == 0))
    candidates = bitmap[good]
    if domain is not None:
        candidates = np.array(domain, dtype=np.int64).reshape(-1,4)
    by_row = defaultdict(list)
    for id0,_,row,state in records:
        by_row[row].append((id0,state))
    answer = {}
    for coords in coalitions(k):
        short = candidates[:,coords]
        for z in product((0,1),repeat=k):
            extensions = candidates[np.all(short == np.array(z), axis=1)]
            if not len(extensions):
                continue
            valid_rows = {tuple(x) for x in extensions.tolist()}
            answer[(coords,z)] = (valid_rows,) + tuple(
                {id0 for row in valid_rows for id0,s in by_row[row] if s == state}
                for state in STATUS
            )
    return answer


def count(table):
    passed = failed_only = blocked_only = unobserved = 0
    for _,p,f,b in table.values():
        if p:
            passed += 1
        elif f:
            failed_only += 1
        elif b:
            blocked_only += 1
        else:
            unobserved += 1
    return len(table),passed,failed_only,blocked_only,unobserved


def compare(records, domain=None):
    all_k = []
    for k in range(1,5):
        p, q = propagate(records,k,domain), invert(records,k,domain)
        need(p == q, "all obligation and witness sets")
        for (coord, z), (_, seen, _, _) in p.items():
            if k > 1 and seen:
                for sub in combinations(range(k),k-1):
                    target = (tuple(coord[j] for j in sub),tuple(z[j] for j in sub))
                    need(seen <= all_k[-1][target][1], "level transfer")
        all_k.append(p)
    return all_k


def reject(rows, msg):
    try:
        validate(rows)
    except ValueError as e:
        need(str(e) == msg, "unexpected diagnosis")
    else:
        raise ValueError("bad row accepted")


def main():
    row = lambda id0, x, s: (id0,VERSION,tuple(map(int,x)),s)
    ok = ("0000","0100","1000","0010","0111","1011","1110")
    base = [row(f"P{i}",x,"pass") for i,x in enumerate(ok)]
    base += [row("F","1111","fail"),row("B","0011","blocked")]
    results = compare(base)
    counts = tuple(map(count,results))
    need(counts == ((8,8,0,0,0),(23,23,0,0,0),(27,25,1,1,0),(11,7,1,1,2)),
         "paper hand counts")
    need(results == compare(base[::-1]), "input order invariance")
    need(counts[-1][0] != counts[-1][1], "not self-denominator")
    with_conflict = compare(base+[row("F2","1110","fail")])
    _, p, f, _ = with_conflict[-1][((0,1,2,3),(1,1,1,0))]
    need(p == {"P6"} and f == {"F2"}, "conflict kept")
    need(not any(compare([],domain=[])), "empty domain with undefined ratio")
    reject(base+[row("BAD","1100","pass")], "inadmissible row")
    reject(base+[base[0]], "duplicate record")
    reject(base+[row("BAD","001","pass")], "invalid shape")
    reject(base+[row("BAD","0000","pending")], "unknown status")
    reject(base+[("BAD","new",(0,0,0,0),"pass")], "unknown version")
    full = [x for x in product((0,1),repeat=3)]
    even = [x for x in full if sum(x) % 2 == 0]
    for pair in combinations(range(3),2):
        need({project(x,pair) for x in even} == set(product((0,1),repeat=2)), "parity pairs")
    need(len(even) == 4 and len(full) == 8, "parity triples")
    legal = [x for x in product((0,1),repeat=4) if admissible(x)]
    cases = 0
    # Binary selection across all eleven legal whole cases.
    for mask in range(1 << len(legal)):
        pos = [(f"S{i}",VERSION,x,"pass") for i,x in enumerate(legal) if mask & (1<<i)]
        compare(pos)
        cases += 1
    print(f"paper-only suites={cases} named=11")
    for i,(u,p,f,b,m) in enumerate(counts,1):
        print(f"k={i} eligible={u} pass={p} fail_only={f} blocked_only={b} unseen={m}")


if __name__ == "__main__":
    main()
