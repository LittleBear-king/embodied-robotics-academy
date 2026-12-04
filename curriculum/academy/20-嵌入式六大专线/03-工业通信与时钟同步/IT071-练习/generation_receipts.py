from itertools import product

KEY = ("bench", "summary", 7, 3, 0)
START, LIMIT = 12, 18


def review(rows, cut, current=KEY, coverage=True):
    values = set()
    tags = []
    for key, role, happened, visible, value in rows:
        if not happened <= visible <= cut:
            tags.append("ORDER_OR_HIDDEN")
        elif key != current:
            tags.append("OTHER_GENERATION" if key[:2] == current[:2] and
                        key[2:4] != current[2:4] else "OTHER_ID")
        elif role != "application":
            tags.append("WRONG_ROLE")
        elif happened < START:
            tags.append("BEFORE_ISSUE")
        elif visible > LIMIT:
            tags.append("EXPIRED")
        else:
            tags.append("CANDIDATE")
            values.add(value)
    status = ("CONFLICT" if len(values) > 1 else
              "CONFIRMED" if values == {"adopted"} else
              "DECLINED" if values == {"declined"} else
              "PENDING" if cut < LIMIT else
              "EXPIRED_UNCONFIRMED" if coverage else "UNPROVEN")
    return status, tuple(tags)


def r(key=KEY, role="application", t=14, seen=15, v="adopted"):
    return key, role, t, seen, v


def main():
    old = ("bench", "summary", 6, 3, 0)
    other_peer = ("bench", "summary", 7, 2, 0)
    other_seq = ("bench", "summary", 7, 3, 7)
    other_stream = ("bench", "preview", 7, 3, 0)
    cases = [
        (([r()], 18), ("CONFIRMED", ("CANDIDATE",))),
        (([r(old)], 18), ("EXPIRED_UNCONFIRMED", ("OTHER_GENERATION",))),
        (([r(other_peer)], 18), ("EXPIRED_UNCONFIRMED", ("OTHER_GENERATION",))),
        (([r(other_seq)], 18), ("EXPIRED_UNCONFIRMED", ("OTHER_ID",))),
        (([r(other_stream)], 18), ("EXPIRED_UNCONFIRMED", ("OTHER_ID",))),
        (([r(role="transport")], 18), ("EXPIRED_UNCONFIRMED", ("WRONG_ROLE",))),
        (([r(t=11)], 18), ("EXPIRED_UNCONFIRMED", ("BEFORE_ISSUE",))),
        (([r(t=12, seen=12)], 18), ("CONFIRMED", ("CANDIDATE",))),
        (([r(t=18, seen=18)], 18), ("CONFIRMED", ("CANDIDATE",))),
        (([r(t=18, seen=19)], 19), ("EXPIRED_UNCONFIRMED", ("EXPIRED",))),
        (([r(t=19, seen=19)], 19), ("EXPIRED_UNCONFIRMED", ("EXPIRED",))),
        (([r(t=16, seen=15)], 18), ("EXPIRED_UNCONFIRMED", ("ORDER_OR_HIDDEN",))),
        (([r()], 14), ("PENDING", ("ORDER_OR_HIDDEN",))),
        (([r(v="declined")], 18), ("DECLINED", ("CANDIDATE",))),
        (([r(),r()], 18), ("CONFIRMED", ("CANDIDATE","CANDIDATE"))),
        (([r(),r(v="declined")], 18), ("CONFLICT", ("CANDIDATE","CANDIDATE"))),
        (([r(),r(old,v="declined")], 18), ("CONFIRMED", ("CANDIDATE","OTHER_GENERATION"))),
        (([], 17), ("PENDING", ())),
        (([], 18), ("EXPIRED_UNCONFIRMED", ())),
    ]
    for i,(args, want) in enumerate(cases, 1):
        got = review(*args)
        if got != want:
            raise AssertionError((i,got,want))
    if review([], 18, coverage=False) != ("UNPROVEN", ()):
        raise AssertionError("coverage")
    if review([r()], 18, coverage=False)[0] != "CONFIRMED":
        raise AssertionError("visible positive witness")

    grid = 0
    for t, s, cut, key, role, label, covered in product(
            range(10,21), range(10,21), range(11,21),
            (KEY,old,other_peer,other_seq,other_stream),
            ("application","transport"), ("adopted","declined"), (False,True)):
        feasible = {(x,y) for y in range(START,min(cut,LIMIT)+1)
                    for x in range(START,y+1)}
        want = ({"adopted":"CONFIRMED","declined":"DECLINED"}[label]
                if (key,role)==(KEY,"application") and (t,s) in feasible else
                "PENDING" if cut<LIMIT else "EXPIRED_UNCONFIRMED" if covered else "UNPROVEN")
        got,_ = review([r(key,role,t,s,label)],cut,coverage=covered)
        if got != want:
            raise AssertionError((t,s,cut,key,role,label,covered,got,want))
        grid += 1
    print("SYNTHETIC ONLY: generation receipt ledger; no devices, clocks, or frames")
    print(f"PASS: {len(cases)+2} fixed cases; {grid} independent deadline contrasts")


if __name__ == "__main__":
    main()
