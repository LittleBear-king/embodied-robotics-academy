from itertools import product

LOAD = ((0, 1), (1, 2), (2, 1), (3, 2))
DENSE = (True, True, True, True)
SPARSE = (False, True, False, True)
OFF = (False,) * 4

def need(ok, detail):
    if not ok:
        raise RuntimeError(detail)

def report(jobs, selected, fee, quota):
    free, prep = 0, 0
    ages, observed, lost = [], [], []
    for i, (arrival, service) in enumerate(jobs):
        done = max(arrival, free) + service
        age = done - arrival
        ages.append(age)
        free = done
        if selected[i]:
            prep += fee
            free += fee
            (observed if len(observed) < quota else lost).append((i, age))
    return tuple(ages), tuple(observed), tuple(lost), prep, free

def oracle(jobs, selected, fee, quota):
    cursor = 0
    ages = []
    for (arrival, service), is_selected in zip(jobs, selected):
        while cursor < arrival:
            cursor += 1
        units = service
        while units:
            units -= 1
            cursor += 1
        ages.append(cursor - arrival)
        if is_selected:
            cursor += sum(1 for _ in range(fee))
    chosen = [i for i, flag in enumerate(selected) if flag]
    return (tuple(ages), tuple((i, ages[i]) for i in chosen[:quota]),
            tuple((i, ages[i]) for i in chosen[quota:]), len(chosen) * fee, cursor)

def main():
    off = report(LOAD, OFF, 2, 2)
    dense = report(LOAD, DENSE, 2, 2)
    sparse = report(LOAD, SPARSE, 2, 2)
    more = report(LOAD, DENSE, 2, 4)
    hidden = report(LOAD[:-1] + ((3, 5),), DENSE, 2, 2)
    checks = (
        off == ((1, 2, 2, 3), (), (), 0, 6),
        dense == ((1, 4, 6, 9), ((0, 1), (1, 4)), ((2, 6), (3, 9)), 8, 14),
        sparse == ((1, 2, 4, 5), ((1, 2), (3, 5)), (), 4, 10),
        max(v for _, v in dense[1]) < max(v for _, v in sparse[1])
        and max(dense[0]) > max(sparse[0]),
        [sum(v <= 4 for v in x[0]) for x in (off, dense, sparse)] == [4, 2, 3],
        dense[0] == more[0] and dense[3:] == more[3:]
        and more[2] == () and max(v for _, v in more[1]) == 9,
        hidden[1] == dense[1] and max(hidden[0]) == 12,
        report(LOAD, DENSE, 2, 0)[0] == dense[0] and report(LOAD, DENSE, 2, 0)[1] == (),
        report(LOAD, DENSE, 0, 2)[0] == off[0],
        [b - a for a, b in zip(off[0], dense[0])] == [0, 2, 4, 6],
    )
    need(all(checks), "fixed contrast")
    n = 0
    for increments, units, selected, fee, cap in product(
        tuple(product(range(3), repeat=2)),
        tuple(product((1, 2), repeat=3)),
        tuple(product((False, True), repeat=3)),
        range(3), range(4),
    ):
        arrivals = 0, increments[0], sum(increments)
        jobs = tuple(zip(arrivals, units))
        need(report(jobs, selected, fee, cap) == oracle(jobs, selected, fee, cap),
             (jobs, selected, fee, cap))
        n += 1
    print("planned 4/4/4; timely truth off/dense/sparse 4/2/3; prep 0/8/4")
    print("dense/sparse observed max 4/5 vs truth max 9/5; quota-only shift shows 4->9, truth unchanged")
    print(f"10 fixed checks; {n} independent tick-calendar comparisons; synthetic only")

if __name__ == "__main__":
    main()
