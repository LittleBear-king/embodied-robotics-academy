"""Completely fictional square paper-card symmetries."""
from itertools import product


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check(a, b):
    require(a and b and len(a) == len(b), "shape")
    n = len(a)
    require(all(len(row) == n for row in a+b), "square")
    require(all(item in (0, 1) for row in a+b for item in row), "glyph")
    return n


def coordinate_views(a, b):
    n = check(a, b)
    edge = n - 1

    def rotate(i, j, k):
        return ((i,j), (edge-j,i), (edge-i,edge-j), (j,edge-i))[k]

    out = []
    for reflect in (False, True):
        for k in range(4):
            grid = [[None]*n for _ in range(n)]
            for i, j in product(range(n), repeat=2):
                x, y = rotate(i, edge-j if reflect else j, k)
                grid[x][y] = b[i][j]
            out.append(tuple(tuple(row) for row in grid))
    return out


def rewrite_views(a, b):
    check(a, b)
    out = []
    for view in (b, tuple(row[::-1] for row in b)):
        for _ in range(4):
            out.append(view)
            view = tuple(zip(*view))[::-1]
    return out


def mismatch(a, b):
    return sum(x != y for u, v in zip(a, b) for x, y in zip(u, v))


def winners(a, views):
    values = [mismatch(a, v) for v in views]
    return min(values), tuple(i for i, x in enumerate(values) if x == min(values))


def test():
    squares = [((a,b),(c,d)) for a,b,c,d in product((0,1), repeat=4)]
    cases = 0
    for a, b in product(squares, repeat=2):
        x, y = coordinate_views(a, b), rewrite_views(a, b)
        require(x == y and winners(a,x) == winners(a,y), "orbit")
        cases += 1
    a = ((0,0,1),(0,1,0),(0,0,0))
    b = coordinate_views(a, a)[1]
    require(coordinate_views(a,b) == rewrite_views(a,b), "three-by-three")
    require(winners(a,coordinate_views(a,b))[0] == 0 and mismatch(a,b)>0, "rotation")
    diag = ((1,0),(0,1))
    require(len(winners(diag,coordinate_views(diag,diag))[1]) == 4, "ambiguity")
    for a,b,why in [((),(),"shape"), (((0,1),),((0,1),),"square"),
                    (((2,),),((0,),),"glyph")]:
        try:
            coordinate_views(a,b)
        except ValueError as exc:
            require(str(exc)==why, "wrong-error")
        else:
            raise RuntimeError("invalid paper square")
    print(f"fictional tile pairs: {cases}; extended contrasts: 3; negative inputs: 3")


if __name__ == "__main__":
    test()
