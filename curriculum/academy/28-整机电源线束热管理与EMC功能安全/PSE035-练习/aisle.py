"""Reachability in a fictional classroom grid. No external inputs."""
from collections import deque


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_grid(width, height, closed, source, target):
    require(width > 0 and height > 0, "invalid-grid")
    grid = {(x, y) for x in range(width) for y in range(height)}
    require(closed <= grid and source in grid and target in grid, "outside-grid")
    require(source not in closed and target not in closed, "closed-endpoint")
    return grid - closed


def flood(width, height, closed, source, target):
    active = check_grid(width, height, closed, source, target)
    parent = {source: None}
    queue = deque([source])
    while queue:
        x, y = v = queue.popleft()
        for u in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if u in active and u not in parent:
                parent[u] = v
                queue.append(u)
    if target not in parent:
        return False, frozenset(parent)
    chain = [target]
    while chain[-1] != source:
        chain.append(parent[chain[-1]])
    return True, tuple(reversed(chain))


def union(width, height, closed, source, target):
    active = check_grid(width, height, closed, source, target)
    parent = {v: v for v in active}

    def root(v):
        while parent[v] != v:
            v = parent[v]
        return v

    for x, y in sorted(active):
        for u in ((x + 1, y), (x, y + 1)):
            if u in active:
                parent[root(u)] = root((x, y))
    return root(source) == root(target)


def verify_witness(active, source, target, reached, witness):
    def edge(a, b):
        return sum(abs(x - y) for x, y in zip(a, b)) == 1

    if reached:
        require(witness[0] == source and witness[-1] == target, "path-ends")
        require(set(witness) <= active, "path-domain")
        require(all(edge(a, b) for a, b in zip(witness, witness[1:])), "path-edge")
    else:
        require(source in witness and target not in witness and witness <= active, "cut-domain")
        require(not any(edge(a, b) for a in witness for b in active - witness), "cut-edge")


def test():
    source, target = (0, 0), (2, 2)
    choices = [(x, y) for x in range(3) for y in range(3) if (x, y) not in (source, target)]
    n = 0
    for mask in range(1 << len(choices)):
        closed = {v for i, v in enumerate(choices) if mask & (1 << i)}
        active = check_grid(3, 3, closed, source, target)
        reached, witness = flood(3, 3, closed, source, target)
        require(reached == union(3, 3, closed, source, target), "cross-check")
        verify_witness(active, source, target, reached, witness)
        n += 1
    a = {(1, 0), (1, 1), (1, 2)}
    b = {(1, 0), (1, 1), (2, 1)}
    require(not flood(3, 3, a, source, target)[0] and flood(3, 3, b, source, target)[0], "same-count")
    examples = [(0, 3, set(), source, target, "invalid-grid"),
                (3, 3, {(3, 0)}, source, target, "outside-grid"),
                (3, 3, {source}, source, target, "closed-endpoint")]
    for w, h, closed, s, t, reason in examples:
        try:
            flood(w, h, closed, s, t)
        except ValueError as exc:
            require(str(exc) == reason, "wrong-error")
        else:
            raise RuntimeError("invalid classroom board accepted")
    print(f"fictional boards: {n}; same-count contrast: 1; negative controls: {len(examples)}")


if __name__ == "__main__":
    test()
