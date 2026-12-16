from fractions import Fraction as F

FIELDS = {"equal": (F(0), F(0)), "shift": (F(1,4), F(0)),
          "tilt": (F(0), F(1))}
SET = (2, 4, 8)


def need(test, reason):
    if not test:
        raise ValueError(reason)


def run(hs, b, c):
    need(bool(hs) and all(h > 0 for h in hs), "nonpositive width")
    need(sum(hs) == 1, "window mismatch")
    x = t = F(0)
    trail = [(t, x)]
    for h in hs:
        x += h*(2*t+b+c*(t-F(1,2)))
        t += h
        trail.append((t, x))
    return trail


def reference(trail, hs, b, c):
    partial = F(0)
    for i, (t, x) in enumerate(trail):
        truth = t*t
        field = b*t+c*(t*t-t)/2
        mesh = -(1+c/2)*partial
        need(x-truth == field+mesh, "decomposition")
        if i < len(hs):
            partial += hs[i]*hs[i]
    return field, mesh


def main():
    exact = {"equal": (F(1,2), F(3,4), F(7,8)),
             "shift": (F(3,4), F(1), F(9,8)),
             "tilt": (F(1,4), F(5,8), F(13,16))}
    for key, (b, c) in FIELDS.items():
        for n, expected in zip(SET, exact[key]):
            hs = (F(1,n),)*n
            path = run(hs, b, c)
            field, mesh = reference(path, hs, b, c)
            need(path[-1] == (1, expected), "hand row")
            print(key, n, expected, field, mesh, expected-1)
    for n in range(1, 17):
        hs = (F(1,n),)*n
        for b, c in FIELDS.values():
            reference(run(hs, b, c), hs, b, c)
    unequal = (F(1,4), F(3,4))
    a = run(unequal, F(0), F(0))
    r = run(unequal[::-1], F(0), F(0))
    need(a[-1] == r[-1] == (1, F(3,8)) and a != r, "order")
    h = (F(1,4),)*4
    need(run(h,F(1,4),F(0))[-1][1] == 1 and run(h,F(1,4),F(0))[2][1] == F(1,4),
         "cancellation")
    for hs, label in (((F(1),F(0)), "nonpositive width"),
                      ((F(1,2),), "window mismatch")):
        try:
            run(hs,F(0),F(0))
        except ValueError as exc:
            need(str(exc) == label, "wrong reason")
        else:
            raise ValueError("invalid plan accepted")
    print("48 grid-field paths; 9 hand rows; 4 controls")


if __name__ == "__main__":
    main()
