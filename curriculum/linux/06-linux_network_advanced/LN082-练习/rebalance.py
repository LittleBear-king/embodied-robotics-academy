from itertools import accumulate, product

def need(ok, text):
    if not ok:
        raise RuntimeError(text)

def plan(a, b, cut, head, setup):
    # Inputs are finite nonnegative paper quantities and scope is [1,a].
    need(0 <= cut <= head <= a and min(a, b, setup) >= 0, "invalid handoff")
    left = tuple(range(1, head + 1))
    start = max(b, cut) + setup
    right = tuple(range(start + 1, start + a - head + 1))
    internal = left + right
    public = tuple(accumulate(internal, max))
    beta = tuple(range(1, b + 1))
    return internal, public, beta

def oracle(a, b, cut, head, setup):
    # Sweep work-table events then publish a verified contiguous prefix.
    finished, published, beta = {}, [], []
    bound = max(head, max(b,cut) + setup + a-head)
    for tick in range(1, bound + 1):
        if tick <= head:
            finished[tick] = tick
        if tick <= b:
            beta.append(tick)
        right_slot = tick - max(b,cut) - setup
        if 1 <= right_slot <= a - head:
            finished[head + right_slot] = tick
        while len(published) + 1 in finished:
            published.append(tick)
    return tuple(finished[i] for i in range(1,a+1)), tuple(published), tuple(beta)

def eligible(ages, horizon):
    return tuple(i for i,t in enumerate(ages,1) if t <= horizon)

def refuses():
    try:
        plan(6,2,4,3,0)
    except RuntimeError as e:
        return str(e) == "invalid handoff"
    return False

def main():
    fixed = plan(6, 2, 2, 6, 0)
    moved = plan(6, 2, 2, 4, 0)
    cost1 = plan(6, 2, 2, 4, 1)
    checks = (
        fixed == ((1,2,3,4,5,6),(1,2,3,4,5,6),(1,2)),
        moved == ((1,2,3,4,3,4),(1,2,3,4,4,4),(1,2)),
        eligible(moved[0],3) == (1,2,3,5) and eligible(moved[1],3) == (1,2,3),
        eligible(moved[1],4) == tuple(range(1,7)),
        eligible(fixed[1],3) == eligible(moved[1],3),
        cost1[1] == (1,2,3,4,4,5),
        plan(6,2,2,4,2)[1][-1] == 6,
        plan(6,2,2,4,3)[1][-1] == 7,
        plan(6,5,2,4,0)[2] == (1,2,3,4,5) and plan(6,5,2,4,0)[1][-1] == 7,
        plan(0,0,0,0,0) == ((),(),()),
        refuses(),
    )
    need(all(checks), "fixed contrasts")
    n = 0
    for a,b,cut,head,setup in product(range(7),range(5),range(7),range(7),range(4)):
        if cut > head or head > a:
            continue
        need(plan(a,b,cut,head,setup) == oracle(a,b,cut,head,setup), (a,b,cut,head,setup))
        n += 1
    print("same 8 jobs; A public tail fixed/moved 6/4; B tail 2/2")
    print("at tick 3 finished A=1,2,3,5 but eligible prefix=1,2,3; setup 0/1/2/3 -> tail 4/5/6/7")
    print(f"11 fixed checks; {n} independent handoff-calendar comparisons; synthetic only")

if __name__ == "__main__":
    main()
