from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import permutations, product

E = tuple(("甲盒", n) for n in range(1, 5))
OTHER = ("甲盒", 5)
LEFT = tuple(zip(E, ((0,4,4),(1,3,4),(2,2,4),(3,1,4))))
RIGHT = ((E[2], (2,2,4)), (E[0], (1,3,4)), (E[1], (1,3,None)), (OTHER, (3,1,4)))


def require(label, got, wanted):
    if got != wanted:
        raise ValueError(f"{label}: {got!r} != {wanted!r}")


def report(left, right):
    def index(rows):
        table = defaultdict(list)
        for key, value in rows:
            table[key].append(value)
        return table
    il, ir = index(left), index(right)
    pairs = tuple(key for key in E if len(il[key]) == len(ir[key]) == 1)
    deltas = []
    holes = []
    for key in pairs:
        for field, (l, r) in enumerate(zip(il[key][0], ir[key][0])):
            if l is None or r is None:
                holes.append((key, field))
            else:
                deltas.append((key, field, F(r)-F(l)))
    absent_l = tuple(key for key in E if not il[key])
    absent_r = tuple(key for key in E if not ir[key])
    nonunique_l = tuple(sorted(k for k, rows in il.items() if len(rows) > 1))
    nonunique_r = tuple(sorted(k for k, rows in ir.items() if len(rows) > 1))
    extra_l = tuple(sorted(set(il).difference(E)))
    extra_r = tuple(sorted(set(ir).difference(E)))
    return pairs, tuple(deltas), tuple(holes), absent_l, absent_r, nonunique_l, nonunique_r, extra_l, extra_r


def scanning_oracle(left, right):
    return tuple((key, col, F(r)-F(l))
                 for key in E
                 if sum(k == key for k, _ in left) == 1
                 and sum(k == key for k, _ in right) == 1
                 for k1, row_l in left if k1 == key
                 for k2, row_r in right if k2 == key
                 for col, (l, r) in enumerate(zip(row_l, row_r))
                 if l is not None and r is not None)


def main():
    baseline = report(LEFT, RIGHT)
    pairs, deltas, holes, absent_l, absent_r, duplicates_l, duplicates_r, extra_l, extra_r = baseline
    require("literal matched keys", pairs, E[:3])
    require("literal missing", (holes, absent_l, absent_r), (((E[1], 2),), (), (E[3],)))
    require("literal duplication and extra state", (duplicates_l, duplicates_r, extra_l, extra_r),
            ((), (), (), (OTHER,)))
    require("cell counts", Counter(d for _, _, d in deltas), Counter({0: 6, 1: 1, -1: 1}))
    require("literal violating cells", tuple(d for d in deltas if d[2]),
            ((E[0], 0, 1), (E[0], 1, -1)))
    require("signed projection hides defect", sum(d for _, _, d in deltas), 0)
    require("absolute projection reveals defect", sum(abs(d) for _, _, d in deltas), 2)
    require("direct scanner", deltas, scanning_oracle(LEFT, RIGHT))

    permutations_checked = 0
    for l, r in product(permutations(LEFT), permutations(RIGHT)):
        require("order independent report", report(l, r), baseline)
        require("independent scanning oracle", scanning_oracle(l, r), deltas)
        permutations_checked += 1
    require("cycle of permutation alternatives", permutations_checked, 576)
    reversed_report = report(RIGHT, LEFT)
    require("swapped sign", reversed_report[1], tuple((k,j,-d) for k,j,d in deltas))
    require("swapped absence and extras", (reversed_report[3], reversed_report[4],
                                          reversed_report[7], reversed_report[8]),
            ((E[3],), (), (OTHER,), ()))

    renamed = tuple((E[3] if k == OTHER else k, row) for k, row in RIGHT)
    renamed_output = report(LEFT, renamed)
    require("rename fixes identity only", (renamed_output[0], renamed_output[4], renamed_output[8]),
            (E, (), ()))
    require("rename keeps violations", tuple(d for d in renamed_output[1] if d[2]),
            ((E[0], 0, 1), (E[0], 1, -1)))
    dup = report(LEFT, RIGHT + ((E[2], (2,1,4)),))
    require("duplicates excluded", (dup[0], len(dup[1]), dup[6]), (E[:2], 5, (E[2],)))
    require("empty comparison", report((), ())[0:2], ((), ()))
    require("empty report retains expected absences", report((), ())[3:5], (E, E))
    layout_right = (4,1,2)
    require("named three-cycle restores columns", (layout_right[1],layout_right[2],layout_right[0]),
            (1,2,4))
    require("inverse cycle is a negative witness", (layout_right[2],layout_right[0],layout_right[1]),
            (2,4,1))
    require("false positional pair has equal values", LEFT[3][1], RIGHT[3][1])
    require("false positional identity differs", LEFT[3][0] == RIGHT[3][0], False)
    print("HM039 offline paired paper records PASS")
    print("expected_pages=4 matched_pages=3 comparable_cells=8 exact_cells=6")
    print("permutation_pairs=576; identity, sign, duplicate, hole, layout witnesses PASS")


if __name__ == "__main__":
    main()
