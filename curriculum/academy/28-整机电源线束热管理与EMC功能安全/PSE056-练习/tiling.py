from itertools import product

SQUARES = tuple(product(range(3), range(3)))


def clean(board):
    if len(set(board)) != len(board) or any(cell not in SQUARES for cell in board):
        raise ValueError("bad classroom square")
    return frozenset(board)


def count_recursive(board):
    def rec(left):
        if not left:
            return 1
        p = min(left)
        total = 0
        for q in left - {p}:
            if abs(p[0]-q[0])+abs(p[1]-q[1]) == 1:
                total += rec(left - {p,q})
        return total
    return rec(clean(board))


def count_edges(board):
    left = clean(board)
    edges = [frozenset((p, q)) for p in left for q in left
             if (p[0] == q[0] and q[1] == p[1]+1)
             or (p[1] == q[1] and q[0] == p[0]+1)]
    covers = {frozenset(): 1}
    for edge in edges:
        new = dict(covers)
        for covered, count in covers.items():
            if covered.isdisjoint(edge):
                union = covered | edge
                new[union] = new.get(union, 0) + count
        covers = new
    return covers.get(left, 0)


def parity(board):
    return sum(1 if (r+c)%2 == 0 else -1 for r,c in board)


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def main():
    fixtures = [
        ((), 1, 0),
        (((0,0),(0,1),(1,0),(1,1)), 2, 0),
        (((0,0),(2,1)), 0, 0),
        (((0,0),(0,1),(0,2)), 0, 1),
        (((0,0),(0,1),(0,2),(1,0),(1,1),(1,2)), 3, 0),
    ]
    for board, count, diff in fixtures:
        require(count_recursive(board) == count_edges(board) == count and parity(board) == diff,
                "worked example")
    viable = 0
    for mask in range(1 << len(SQUARES)):
        board = tuple(cell for i, cell in enumerate(SQUARES) if mask & (1 << i))
        a = count_recursive(board)
        require(a == count_edges(board), "exact count")
        require(a == 0 or parity(board) == 0, "necessary coloring")
        viable += a != 0
    for bad in [((0,0),(0,0)), ((3,0),)]:
        for f in (count_edges, count_recursive):
            try:
                f(bad)
            except ValueError:
                pass
            else:
                raise RuntimeError("bad board accepted")
    print(f"PSE056 fictional boards=512 tileable={viable}")
    print("worked=5 malformed=2 parity-is-not-sufficiency=yes")


if __name__ == "__main__":
    main()
