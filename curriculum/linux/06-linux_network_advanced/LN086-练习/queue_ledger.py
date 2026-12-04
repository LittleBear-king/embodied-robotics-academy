from collections import deque
from itertools import combinations_with_replacement, product

def need(ok, why):
    if not ok:
        raise RuntimeError(why)

def timeline(arrivals, closed):
    queue, starts, depth = deque(), [], []
    i = tick = 0
    while len(starts) < len(arrivals):
        while i < len(arrivals) and arrivals[i] == tick:
            queue.append(i)
            i += 1
        depth.append(len(queue))
        if tick not in closed and queue:
            queue.popleft()
            starts.append(tick)
        tick += 1
    return tuple(starts), tuple(depth)

def oracle(arrivals, closed):
    # Ordered available cells and a residual index; no explicit queue.
    slots = [t for t in range(max(arrivals, default=0)+len(arrivals)+len(closed)+1)
             if t not in closed]
    cursor = 0
    assigned = []
    for a in arrivals:
        i = next(k for k,t in enumerate(slots[cursor:],cursor) if t >= a)
        assigned.append(slots[i])
        cursor = i + 1
    depth = tuple(sum(a <= t <= s for a,s in zip(arrivals,assigned))
                  for t in range(assigned[-1]+1)) if assigned else ()
    return tuple(assigned), depth

def waits(arrivals, starts):
    return tuple(s-a for a,s in zip(arrivals, starts))

def main():
    smooth = (0,1,2,3,4,5)
    burst = (0,0,0,3,4,5)
    a,d = timeline(smooth,set())
    b,e = timeline(burst,set())
    c,f = timeline(smooth,{1,2})
    w = waits(burst,b)
    by_group = tuple(max(w[i] for i in group) for group in ((0,1,4),(2,3,5)))
    checks = (
        a == b == tuple(range(6)),
        d == (1,)*6 and e == (3,2,1,1,1,1),
        waits(smooth,a) == (0,)*6 and w == (0,1,2,0,0,0),
        c == (0,3,4,5,6,7) and waits(smooth,c) == (0,2,2,2,2,2),
        max(f) == max(e) == 3,
        by_group == (1,2),
        sum(x <= 1 for x in w) == 5,
        timeline((), {1,2}) == ((),()),
        sum(e) == sum(w) + len(burst) and sum(f) == sum(waits(smooth,c)) + len(smooth),
    )
    need(all(checks), "fixed contrasts")
    n = 0
    for size in range(6):
        for arrivals, flags in product(combinations_with_replacement(range(5),size), product((False,True),repeat=5)):
            closed = {i for i,value in enumerate(flags) if value}
            result = timeline(arrivals,closed)
            need(result == oracle(arrivals,closed), (arrivals,closed))
            need(sum(result[1]) == sum(waits(arrivals,result[0]))+len(arrivals), result)
            n += 1
    print("same completions 1..6; smooth/burst tail wait 0/2; burst A/B tail 1/2")
    print("same peak depth 3 for burst/outage, but 1 vs 5 jobs wait two; prefix depth-area checked")
    print(f"9 fixed checks; {n} independent calendar and area comparisons; synthetic only")

if __name__ == "__main__":
    main()
