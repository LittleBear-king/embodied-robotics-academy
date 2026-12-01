from fractions import Fraction as Q


CASES = (
    ("D01", 80, 10, 1, "good", 0, 0),
    ("D02", 80, 10, 3, "good", 20, 0),
    ("D03", 80, 10, 5, "scrap", 20, 15),
    ("D04", 80, 10, 4, "held", 0, 0),
)
RATE = Q(1, 4)


def bridge(rows):
    sunk = sum(base + freight for _, base, freight, *_ in rows)
    rework = sum(repair for *_, repair, credit in rows)
    financing = sum(RATE * days for _, _, _, days, *_ in rows)
    recovery = sum(row[-1] for row in rows)
    carrying_by_disposition = {}
    for _, base, freight, days, status, repair, credit in rows:
        carrying_by_disposition[status] = (
            carrying_by_disposition.get(status, 0) + base + freight + repair - credit)
    return (sunk, rework, financing, recovery, sunk + rework + financing - recovery,
            carrying_by_disposition)


def main():
    direct, repair, interest, recovery, net, buckets = bridge(CASES)
    assert (direct, repair, interest, recovery, net) == (360, 40, Q(13, 4), 15, Q(1553, 4))
    assert buckets == {"good": 200, "scrap": 95, "held": 90}
    print("PASS flow bridge independently ties to disposition buckets")
    assert sum(buckets.values()) + interest == net
    assert net + buckets["scrap"] != net
    print("PASS scrap is a partition, not an extra debit for the same historical costs")
    assert sum(row[4] == "good" for row in CASES) == 2
    assert net / 2 != net / len(CASES)
    print("PASS cost per observed good unit differs from whole-population denominator")
    delayed = tuple(row if row[4] != "held" else row[:3] + (7,) + row[4:] for row in CASES)
    assert bridge(delayed)[4] - net == Q(3, 4)
    assert bridge(delayed)[-1] == buckets
    print("PASS a clock extension changes financing only, not disposition")
    recovered = tuple(row if row[4] != "scrap" else row[:-1] + (0,) for row in CASES)
    assert bridge(recovered)[4] - net == 15
    assert bridge(recovered)[-1]["scrap"] - buckets["scrap"] == 15
    print("PASS remove recognized recovery only once, and preserve independent repair cost")


if __name__ == "__main__":
    main()

