from itertools import product
import json


def require(ok, note):
    if not ok:
        raise RuntimeError(note)


def exhaustive(frames, vmax):
    paths = [route for route in product(*frames)
             if all(abs(a-b) <= vmax for a, b in zip(route, route[1:]))]
    support = tuple(frozenset(route[k] for route in paths) for k in range(len(frames)))
    return len(paths), support, min(paths, default=None)


def reachability(frames, vmax):
    prefix = [{p: 1 for p in frames[0]}]
    for frame in frames[1:]:
        counts = {}
        for p in frame:
            n = sum(n for q, n in prefix[-1].items() if abs(p-q) <= vmax)
            if n:
                counts[p] = n
        prefix.append(counts)
    suffix = [set() for _ in frames]
    suffix[-1] = set(frames[-1])
    for k in range(len(frames)-2, -1, -1):
        suffix[k] = {p for p in frames[k] if any(abs(p-q) <= vmax for q in suffix[k+1])}
    support = tuple(frozenset(prefix[k].keys() & suffix[k]) for k in range(len(frames)))
    count = sum(prefix[-1].values())
    if not count:
        return count, support, None
    route = [min(suffix[0])]
    for candidates in suffix[1:]:
        route.append(min(p for p in candidates if abs(p-route[-1]) <= vmax))
    return count, support, tuple(route)


def main():
    domain = (0, 1, 2, 3, 4)
    frames = ((), (0,), (2,), (4,), (1, 3), (0, 4), (1, 2, 3), domain)
    compared = 0
    for history, vmax in product(product(frames, repeat=4), (0, 1, 2)):
        expected = exhaustive(history, vmax)
        observed = reachability(history, vmax)
        require(expected == observed, f"path/support/count mismatch: {history}, {vmax}")
        compared += 1

    guided = ((0,), (1, 3), (2,), (1, 3), (4,))
    branched = ((0,), (1, 3), (2,), (1, 3), (2,))
    gap = ((2,), domain, domain, (2,))
    hidden_states = reachability(gap, 1)[1]
    checks = (
        (reachability(guided, 1)[::2] == (1, (0, 1, 2, 3, 4)), "tail forces non-greedy path"),
        (reachability(branched, 1)[0] == 2, "same endpoint does not identify trajectory"),
        (reachability(((0,), (), (0,)), 1)[0] == 0, "empty set is contradiction"),
        (reachability(((0,), domain, (2,)), 1)[::2] == (1, (0, 1, 2)), "missing frame is open"),
        (reachability(((0,), (2,), (4,)), 1)[0] == 0, "all layers nonempty still fail"),
        (1 in hidden_states[1] and 3 in hidden_states[2] and abs(1-3) > 1,
         "supported coordinates not independently combinable"),
        (reachability(((0,), (0, 2, 4), (4,)), 1)[0] == 0, "holes cannot be safely filled"),
        (reachability(((0,), (0, 4), (4,)), 0)[0] == 0, "zero limit requires fixed point"),
        (reachability(((4,), (0, 4), (4,)), 0)[::2] == (1, (4,4,4)), "fixed point witness"),
    )
    for ok, label in checks:
        require(ok, label)
    print(json.dumps({"replays": compared, "controls": len(checks),
                      "tracks": ["exhaustive_paths", "forward_backward"],
                      "scope": "fictional_paper_marks"}, sort_keys=True))


if __name__ == "__main__":
    main()
