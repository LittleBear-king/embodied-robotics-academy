from fractions import Fraction


def model(n, durations, change=None):
    if n <= 0 or not durations or min(durations) <= 0:
        raise ValueError("positive dimensions")
    calendar = [[0] * len(durations) for _ in range(n)]
    for i, unit in enumerate(calendar):
        for j, duration in enumerate(durations):
            arrival = unit[j - 1] if j else 0
            ready = calendar[i - 1][j] if i else 0
            if change and (i,j) == change[:2]:
                ready += change[2]
            unit[j] = max(arrival, ready) + duration
    return calendar


def expect(label, got, want):
    if got != want:
        raise AssertionError(f"{label}: got {got}, expected {want}")
    print(f"{label}: {got}")


def run():
    n = 8
    times = (4,6,3)
    rack = model(n,times)
    completions = [r[-1] for r in rack]
    expect("demand takt", Fraction(40,n), 5)
    expect("total unit content", sum(times), 13)
    expect("first departures", completions, [13,19,25,31,37,43,49,55])
    expect("closed-form finite starts", completions,
           [sum(times)+i*max(times) for i in range(n)])
    expect("single shared resource", n*sum(times), 104)
    expect("gross by right-closed cutoff 40", sum(t<=40 for t in completions), 5)
    expect("right-closed boundary 37", sum(t<=37 for t in completions), 5)
    expect("right-open boundary 37", sum(t<37 for t in completions), 4)
    expect("count no spare keepers", sum(t<=40 and i not in (1,3)
                                        for i,t in enumerate(completions)), 3)
    changed = [r[-1] for r in model(n,times,(3,1,5))]
    expect("five-tick change after third at station 2", changed,
           [13,19,25,36,42,48,54,60])
    expect("different station can match same finite count",
           sum(r[-1]<=40 for r in model(n,(4,6,2))), 5)
    expect("strictly faster bottleneck supports last-card improvement",
           model(n,(4,5,3))[-1][-1], 47)


if __name__ == "__main__":
    run()
