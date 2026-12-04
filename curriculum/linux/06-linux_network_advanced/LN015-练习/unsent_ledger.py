"""SYNTHETIC ONLY: counters, local paper logs, no system/network input."""
from itertools import product


def check(got, want):
    if got != want:
        raise AssertionError((got, want))


# accepted, first-send frontier, receiving TCP prefix, acknowledged prefix,
# peer read prefix, peer applied prefix; each row is an atomic paper snapshot.
def project(s):
    w, n, p, a, r, c = s
    if any(type(x) is not int for x in s) or not (0 <= a <= p <= n <= w and 0 <= c <= r <= p):
        raise ValueError("inconsistent paper snapshot")
    return w - n, w - a, n - a, p - r, r - c


def compare(left, right):
    # version, connection identity, generation, direction, paper cut, state
    if left[:4] != right[:4]:
        return "IDENTITY"
    if left[4] != right[4]:
        return "CUT"
    if left[5] != "ESTABLISHED" or right[5] != "ESTABLISHED":
        return "STATE"
    return "COMPARABLE"


def timeline(events):
    source, peer = [], []
    s = [0] * 6
    for tick, stage, amount in events:
        s[stage] += amount
        u, o, f, unread, pending = project(s)
        source.append((tick, s[0], s[1], s[3], u, o, f))
        peer.append((tick, s[2], s[4], s[5], unread, pending))
    return source, peer


def main():
    events = [(0, 0, 12), (1, 1, 8), (2, 2, 8), (3, 3, 5),
              (4, 4, 3), (5, 1, 4), (6, 2, 4), (7, 3, 7),
              (8, 4, 9), (9, 5, 12)]
    source, peer = timeline(events)
    fixed = [
        (source[0], (0, 12, 0, 0, 12, 12, 0)),
        (source[1], (1, 12, 8, 0, 4, 12, 8)),
        (source[3], (3, 12, 8, 5, 4, 7, 3)),
        (source[5][-3:], (0, 7, 7)),
        (source[7][-3:], (0, 0, 0)),
        (peer[7], (7, 12, 3, 0, 9, 3)),
        (peer[8], (8, 12, 12, 0, 0, 12)),
        (peer[9][-2:], (0, 0)),
    ]
    row = ("L1", "paper-link", 1, "A>B", 7, "ESTABLISHED")
    for field, value, expected in [(0, "L2", "IDENTITY"), (1, "other", "IDENTITY"),
        (2, 2, "IDENTITY"), (3, "B>A", "IDENTITY"), (4, 6, "CUT"), (5, "LISTEN", "STATE")]:
        changed = list(row)
        changed[field] = value
        fixed.append((compare(row, tuple(changed)), expected))
    fixed.append((compare(row, row), "COMPARABLE"))
    for got, want in fixed:
        check(got, want)
    for bad in [(2, 3, 0, 0, 0, 0), (4, 3, 2, 3, 0, 0), (4, 3, 2, 1, 1, 2),
                (True, 0, 0, 0, 0, 0)]:
        try:
            project(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)
    independent = 0
    for w, n, p, a, r, c in product(range(6), repeat=6):
        if not (c <= r <= p <= n <= w and a <= p):
            continue
        accepted, first, received, ack, read, done = (set(range(x)) for x in (w,n,p,a,r,c))
        check(project((w,n,p,a,r,c)), tuple(map(len, (
            accepted-first, accepted-ack, first-ack, received-read, read-done))))
        independent += 1
    check(independent, 882)
    print("SYNTHETIC ONLY: tick written next una unsent outq sent-not-cum-acked")
    for row in source:
        print("A", *row)
    print("SYNTHETIC ONLY: tick received read applied unread unapplied")
    for row in peer:
        print("B", *row)
    print(f"{len(fixed) + 4} fixed + {independent} independent contrasts passed")


if __name__ == "__main__":
    main()
