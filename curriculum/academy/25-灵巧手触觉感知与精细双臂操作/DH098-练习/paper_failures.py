from itertools import product, combinations

def box_scan(y):
    status = []
    for mask, value in enumerate(y):
        if not mask:
            continue
        small = [v for n, v in enumerate(y) if n and n != mask and n & mask == n]
        if value == 1 and all(v == 0 for v in small):
            status.append((mask, "certain"))
        elif value != 0 and all(v != 1 for v in small):
            status.append((mask, "possible"))
    return tuple(status)

def worlds(y):
    blanks = [i for i, v in enumerate(y) if v == 2]
    success_sets = []
    for vals in product((0, 1), repeat=len(blanks)):
        row = list(y)
        for j, v in zip(blanks, vals):
            row[j] = v
        minimal = []
        for width in (1, 2, 3):
            for bits in combinations((1, 2, 4), width):
                mask = sum(bits)
                if row[mask] == 1 and not any(m & mask == m for m in minimal):
                    minimal.append(mask)
        success_sets.append(set(minimal))
    union, inter = set.union(*success_sets), set.intersection(*success_sets)
    return tuple((m, "certain" if m in inter else "possible") for m in sorted(union))

def main():
    for cells in product((0, 1, 2), repeat=7):
        y = (0,) + cells
        if box_scan(y) != worlds(y):
            raise RuntimeError(f"dual mismatch: {y}")
    tests = [
        ((0,0,0,1,0,0,0,1), ((3,"certain"),)),
        ((0,2,0,1,0,0,0,1), ((1,"possible"),(3,"possible"))),
        ((0,1,0,1,0,0,0,1), ((1,"certain"),)),
        ((0,1,1,0,0,0,0,0), ((1,"certain"),(2,"certain"))),
        ((0,0,0,0,0,0,0,2), ((7,"possible"),)),
        ((0,0,0,0,0,0,0,0), ()),
        ((0,1,0,0,0,0,0,1), ((1,"certain"),)),
        ((0,0,0,0,0,1,1,1), ((5,"certain"),(6,"certain"))),
    ]
    for y, target in tests:
        if box_scan(y) != target or worlds(y) != target:
            raise RuntimeError(f"named control failed: {y}")
    print("ternary_ledgers=2187 binary_completions=16384 named=8")

if __name__ == "__main__":
    main()
