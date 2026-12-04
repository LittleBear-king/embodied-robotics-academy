"""SYNTHETIC ONLY. Fixed byte labels in pure memory; not a TCP simulator."""
from itertools import product

CAPS = (9, 4, 4, 5)
STEPS = (("offer", 6), ("accept", 5), ("move", 2), ("read", 2),
         ("accept", 5), ("move", 4), ("read", 3), ("apply", 4),
         ("read", 4), ("apply", 9))
OP = {"offer": 0, "accept": 1, "move": 2, "read": 3, "apply": 4}


def sizes_step(q, action, demand, caps=CAPS):
    if action not in OP or type(demand) is not int or demand < 0:
        raise ValueError("invalid paper action")
    j = OP[action]
    supply = q[j-1] if j else demand
    space = caps[j] - q[j] if j < 4 else demand
    n = min(demand, supply, space)
    p = list(q)
    p[j] += n
    if j:
        p[j-1] -= n
    return tuple(p), n


def build(q):
    rows = []
    base = 0
    for count in reversed(q):
        rows.append(list(range(base, base + count)))
        base += count
    return list(reversed(rows))


def labels_step(q, action, demand, caps=CAPS):
    j = OP[action]
    parts = build(q)
    next_id = sum(q)
    moved = []
    for _ in range(demand):
        if j and not parts[j-1]:
            break
        if j != 4 and len(parts[j]) == caps[j]:
            break
        if j:
            token = parts[j-1].pop(0)
        else:
            token, next_id = next_id, next_id + 1
        parts[j].append(token)
        moved.append(token)
    ordered = [token for zone in reversed(parts) for token in zone]
    check(ordered, list(range(next_id)))
    return tuple(map(len, parts)), len(moved), moved


def check(got, want):
    if got != want:
        raise AssertionError((got, want))


def trace(steps):
    q = (0, 0, 0, 0, 0)
    out = []
    for tick, (act, asked) in enumerate(steps):
        nxt, moved = sizes_step(q, act, asked)
        expected, count, labels = labels_step(q, act, asked)
        check((nxt, moved), (expected, count))
        out.append((tick, act, asked, moved, nxt, tuple(labels)))
        q = nxt
    return out


def main():
    rows = trace(STEPS)
    states = [r[4] for r in rows]
    fixed = [
        (states, [(6,0,0,0,0),(2,4,0,0,0),(2,2,2,0,0),(2,2,0,2,0),
                  (0,4,0,2,0),(0,0,4,2,0),(0,0,1,5,0),(0,0,1,1,4),
                  (0,0,0,2,4),(0,0,0,0,6)]),
        ([r[3] for r in rows], [6,4,2,2,2,4,3,4,1,2]),
        (rows[1][-1], (0,1,2,3)), (rows[4][-1], (4,5)),
        (rows[7][-1], (0,1,2,3)), (rows[9][-1], (4,5)),
        (sum(states[4][:4]), sum(states[5][:4])),
        (sizes_step((0,0,2,5,0), "read", 2), ((0,0,2,5,0),0)),
        (sizes_step((7,4,0,0,0), "accept", 2), ((7,4,0,0,0),0)),
        (sizes_step((7,0,0,0,0), "accept", 0), ((7,0,0,0,0),0)),
        (sizes_step((9,0,0,0,0), "offer", 2), ((9,0,0,0,0),0)),
    ]
    for got, want in fixed:
        check(got, want)
    for action, demand in (("absent",1), ("offer",-1), ("read",True)):
        try:
            sizes_step((0,)*5, action, demand)
        except ValueError:
            pass
        else:
            raise AssertionError((action,demand))
    n = 0
    for q in product(range(4), repeat=5):
        for action, demand in product(OP, range(5)):
            got = sizes_step(q, action, demand, (3,)*4)
            check(got, labels_step(q, action, demand, (3,)*4)[:2])
            change = int(action == "offer") * got[1]
            check(sum(got[0])-sum(q), change)
            n += 1
    check(n, 25600)
    print("SYNTHETIC ONLY: tick actor operation asked moved state labels")
    for tick, act, asked, moved, q, labels in rows:
        print(tick, "A" if OP[act] < 3 else "B", act, asked, moved, q, labels)
    print(f"{len(fixed)+3} fixed + {n} independent label contrasts passed")


if __name__ == "__main__":
    main()
