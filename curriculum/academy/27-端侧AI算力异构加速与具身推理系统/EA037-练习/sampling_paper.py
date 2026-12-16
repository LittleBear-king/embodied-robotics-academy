from fractions import Fraction as F
from math import prod

PLANS = {"euler1": ("single", 1), "euler2": ("single", 2),
         "euler4": ("single", 4), "euler8": ("single", 8),
         "average2": ("average", 2), "average4": ("average", 4)}


def need(test, label):
    if not test:
        raise ValueError(label)


def run(mode, widths, x=F(1)):
    need(mode in ("single", "average"), "bad mode")
    need(bool(widths) and all(0 < h <= 1 for h in widths), "bad width")
    need(sum(widths) == 1, "bad window")
    calls = 0
    path = [x]
    for h in widths:
        start = -x
        calls += 1
        if mode == "average":
            trial = x+h*start
            tail = -trial
            calls += 1
            x += h*(start+tail)/2
        else:
            x += h*start
        path.append(x)
    return path, calls


def product(mode, widths, start):
    return start*prod((1-h if mode == "single" else 1-h+h*h/2) for h in widths)


def main():
    expected = {"euler1": (0, 1), "euler2": (F(1, 4), 2),
                "euler4": (F(81, 256), 4), "euler8": (F(5764801, 16777216), 8),
                "average2": (F(25, 64), 4), "average4": (F(390625, 1048576), 8)}
    reference = expected["euler8"][0]
    for name, (mode, n) in PLANS.items():
        hs = (F(1, n),)*n
        path, calls = run(mode, hs)
        need((path[-1], calls) == expected[name], "hand row")
        print(name, n, calls, path[-1], abs(path[-1]-reference))
    count = 0
    for n in range(1, 17):
        hs = (F(1, n),)*n
        for start in (F(-1), F(0), F(1)):
            for mode in ("single", "average"):
                path, calls = run(mode, hs, start)
                need(path[-1] == product(mode, hs, start), "factor")
                need(len(path) == n+1 and calls == n*(1+(mode == "average")), "ledger")
                need(all(abs(path[i+1]) <= abs(path[i]) for i in range(n)), "magnitude")
                count += 1
    unequal = (F(1, 4), F(3, 4))
    need(run("single", unequal)[0][-1] == F(3, 16), "unequal")
    need(run("single", unequal)[0] != run("single", unequal[::-1])[0], "path order")
    for mode, hs, label in (("unknown", (F(1),), "bad mode"),
                            ("single", (F(1, 2),), "bad window"),
                            ("single", (F(1), F(0)), "bad width")):
        try:
            run(mode, hs)
        except ValueError as exc:
            need(str(exc) == label, "wrong reason")
        else:
            raise ValueError("invalid schedule accepted")
    print(f"{count} factor comparisons; 6 hand rows; 5 controls")


if __name__ == "__main__":
    main()
