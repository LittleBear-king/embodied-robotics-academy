"""Finite fictional bookmark language; no external input or equipment."""
from itertools import product


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def validate(cards, start):
    require(start in {"left", "right"}, "start")
    require(all(c in {"moon", "pause", "sun"} for c in cards), "card")


def walk(cards, start):
    validate(cards, start)
    out = [start]
    for c in cards:
        out.append({"moon": "left", "sun": "right"}.get(c, out[-1]))
    return tuple(out)


def prefixes(cards, start):
    validate(cards, start)
    ans = [start]
    for i in range(1, len(cards)+1):
        nonempty = [c for c in cards[:i] if c != "pause"]
        if not nonempty:
            ans.append(start)
        elif nonempty[-1] == "moon":
            ans.append("left")
        else:
            ans.append("right")
    return tuple(ans)


def test():
    n = 0
    for length in range(8):
        for cards in product(("moon", "pause", "sun"), repeat=length):
            for state in ("left", "right"):
                require(walk(cards, state) == prefixes(cards, state), "cross-check")
                n += 1
    require(walk(("moon", "pause"), "right")[-1] == "left", "moon-prefix")
    require(walk(("sun", "pause"), "right")[-1] == "right", "sun-prefix")
    require(walk(("sun", "moon"), "right")[-1] != walk(("moon", "sun"), "right")[-1], "order")
    for cards, state, reason in [(("x",), "left", "card"), ((), "unknown", "start"),
                                 (("pause", "Sun"), "right", "card")]:
        try:
            walk(cards, state)
        except ValueError as exc:
            require(str(exc) == reason, "wrong-error")
        else:
            raise RuntimeError("bad classroom input accepted")
    print(f"fictional book trails: {n}; order/memory controls: 3; negative cases: 3")


if __name__ == "__main__":
    test()
