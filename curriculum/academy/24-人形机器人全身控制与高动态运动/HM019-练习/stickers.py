from itertools import product


def check(ok, message):
    if not ok:
        raise ValueError(message)


def arithmetic(total):
    check(type(total) is int and total >= 0, "nonnegative integer total")
    result = []
    for y in range(total//3+1):
        x, rem = divmod(total-3*y, 4)
        if rem == 0 and x <= 2 and y <= 3:
            result.append((x,y))
    return sorted(result)


def main():
    # Construct the whole allowed catalogue before looking at a requested total.
    notes = {}
    for x,y in product(range(3),range(4)):
        notes.setdefault(4*x+3*y,[]).append((x,y))
    for total in range(19):
        check(arithmetic(total) == notes.get(total, []), "catalogue cross-check")
    check(max(notes) == 17 and len(notes) == 12, "finite catalogue size")
    check(arithmetic(5) == [] and arithmetic(14) == [(2,2)], "inside and missing")
    check(arithmetic(17) == [(2,3)] and arithmetic(18) == [], "top and outside")
    check(arithmetic(0) == [(0,0)], "empty catalogue selection")
    # A witness to real-valued feasibility does not witness integer feasibility.
    check(4*(5/4)+3*0 == 5 and 0 < 5/4 < 2 and not arithmetic(5), "strict relaxation")
    for invalid in (-1, True, "7"):
        try:
            arithmetic(invalid)
        except ValueError:
            continue
        raise RuntimeError("invalid total accepted")
    print("candidate totals:", sorted(notes))
    print("inside gap 5: none; valid 14:", arithmetic(14))
    print("19 catalogue cross-checks; boundaries and invalid types: OK")


if __name__ == "__main__":
    main()
