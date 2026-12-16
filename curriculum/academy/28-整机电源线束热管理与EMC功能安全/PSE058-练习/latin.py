from itertools import permutations, product

N = 3
VALUES = set(range(N))
COORDS = tuple(product(range(N), repeat=2))
ROWS = tuple(permutations(range(N)))


def check(clues):
    result = {}
    for r, c, v in clues:
        if any(type(i) is not int or not 0 <= i < N for i in (r,c,v)) or (r,c) in result:
            raise ValueError("bad worksheet token")
        result[r,c] = v
    return result


def whole_rows(clues):
    g = check(clues)
    accepted = set()
    for grid in product(ROWS, repeat=N):
        if any(len({row[c] for row in grid}) != N for c in range(N)):
            continue
        if all(grid[r][c] == v for (r,c),v in g.items()):
            accepted.add(grid)
    return accepted


def individual_cells(clues):
    g = check(clues)
    row_used = [set() for _ in range(N)]
    col_used = [set() for _ in range(N)]
    slots = {}
    accepted = set()
    def visit(i):
        if i == len(COORDS):
            accepted.add(tuple(tuple(slots[r,c] for c in range(N)) for r in range(N)))
            return
        r,c = COORDS[i]
        choices = {g[r,c]} if (r,c) in g else VALUES
        for v in choices - row_used[r] - col_used[c]:
            row_used[r].add(v)
            col_used[c].add(v)
            slots[r,c] = v
            visit(i+1)
            del slots[r,c]
            row_used[r].remove(v)
            col_used[c].remove(v)
    visit(0)
    return accepted


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def main():
    complete = tuple((r,c,(r+c)%N) for r,c in COORDS)
    fixtures = [((),12), (((0,0,0),(0,1,0)),0), (((0,0,0),),4),
                (((0,0,0),(0,1,1),(1,0,1)),1), (complete,1)]
    for clues, n in fixtures:
        require(whole_rows(clues) == individual_cells(clues), "example agreement")
        require(len(whole_rows(clues)) == n, "example count")
    histogram = {}
    for mask in range(1 << len(COORDS)):
        clues = tuple(clue for i,clue in enumerate(complete) if mask & (1<<i))
        a = whole_rows(clues)
        require(a == individual_cells(clues), "same exact witnesses")
        histogram[len(a)] = histogram.get(len(a), 0)+1
    for invalid in [((0,0,0),(0,0,0)), ((3,0,0),), ((0,0,True),)]:
        for method in (whole_rows,individual_cells):
            try:
                method(invalid)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid token")
    print("PSE058 fictional masks=512", " ".join(f"{k}:{v}" for k,v in sorted(histogram.items())))
    print("worked=5 malformed=3 same-set-of-witnesses=yes")


if __name__ == "__main__":
    main()
