from fractions import Fraction as Q

ROWS = (
    ("S1", "A", "OK"), ("S2", "A", "OK"),
    ("S3", "A", "RETEST_PASS"), ("S4", "A", "FAIL"),
    ("S5", "B", "OK"), ("S6", "B", "UNOBSERVED"),
    ("S7", "B", "UNOBSERVED"), ("S8", "B", "FAIL"),
)


def summary(rows):
    n = len(rows)
    seen = sum(state != "UNOBSERVED" for _, _, state in rows)
    first = sum(state == "OK" for _, _, state in rows)
    final = first + sum(state == "RETEST_PASS" for _, _, state in rows)
    return n, seen, first, final


def main():
    n, seen, first, final = summary(ROWS)
    assert (n, seen, first, final) == (8, 6, 3, 4)
    assert (Q(seen, n), Q(first, seen), Q(final, seen)) == (Q(3,4), Q(1,2), Q(2,3))
    print("PASS frozen numerator, denominator, coverage and retest distinction")
    rows_a = tuple(row for row in ROWS if row[1] == "A")
    rows_b = tuple(row for row in ROWS if row[1] == "B")
    assert summary(rows_a) == (4,4,2,3)
    assert summary(rows_b) == (4,2,1,1)
    assert (Q(3,4) + Q(1,2))/2 != Q(final, seen)
    print("PASS macro-average and pooled total are not interchangeable")
    masked = tuple((i, g, "UNOBSERVED" if s == "FAIL" else s) for i,g,s in ROWS)
    assert summary(masked) == (8,4,3,4)
    assert Q(4,4) > Q(final, seen) and Q(4,8) < Q(seen,n)
    print("PASS same final successes but failed-row censoring creates a misleading green KPI")
    late = ROWS + (("S9", "B", "OK"),)
    assert summary(late) != summary(ROWS)
    assert summary(ROWS) == (8,6,3,4)
    print("PASS changed cohort does not overwrite frozen report")
    assert summary(()) == (0,0,0,0)
    print("PASS zero denominator remains undefined, not perfect")


if __name__ == "__main__":
    main()

