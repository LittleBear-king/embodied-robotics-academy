"""Fictional address-like slots, not addresses or hardware measurements."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Row:
    box: str
    epoch: str
    category: str
    start: int
    end: int


LEAF = {"occupied", "reserved", "unassigned"}


def need(statement, message):
    if not statement:
        raise ValueError(message)


def audit(rows, box, epoch, limit):
    need(limit > 0, "invalid universe")
    matching = [r for r in rows if (r.box, r.epoch) == (box, epoch)]
    foreign = len(rows) - len(matching)
    view = 0
    leaves = []
    for row in matching:
        need(0 <= row.start < row.end <= limit, "out of universe")
        if row.category == "summary-view":
            view += row.end - row.start
        else:
            need(row.category in LEAF, "not a leaf")
            leaves.append(row)
    counts = dict.fromkeys(sorted(LEAF), 0)
    end = 0
    unknown = largest = 0
    for row in sorted(leaves, key=lambda r: (r.start, r.end)):
        need(row.start >= end, "overlapping leaves")
        unknown += row.start - end
        width = row.end - row.start
        counts[row.category] += width
        if row.category == "unassigned":
            # The fixture policy takes the largest declared extent, not a merged one.
            largest = max(largest, width)
        end = row.end
    unknown += limit - end
    need(sum(counts.values()) + unknown == limit, "accounting identity")
    return tuple(counts.values()), unknown, largest, view, foreign


def main():
    rows = [
        Row("Q", "E1", "reserved", 0, 3),
        Row("Q", "E1", "occupied", 3, 10),
        Row("Q", "E1", "unassigned", 10, 13),
        Row("Q", "E1", "occupied", 13, 16),
        Row("Q", "E1", "unassigned", 18, 20),
        Row("Q", "E1", "summary-view", 3, 16),
        Row("Q", "E0", "unassigned", 16, 18),
        Row("Other", "E1", "unassigned", 16, 18),
    ]
    expected = ((10, 3, 5), 2, 3, 13, 2)
    need(audit(rows, "Q", "E1", 20) == expected, "main witness")
    need(audit(rows[::-1], "Q", "E1", 20) == expected, "order witness")
    alternate = [r for r in rows if r.category != "unassigned" or r.epoch != "E1" or r.box != "Q"]
    alternate += [Row("Q", "E1", "unassigned", 10, 12),
                  Row("Q", "E1", "unassigned", 12, 13),
                  Row("Q", "E1", "unassigned", 18, 20)]
    need(audit(alternate, "Q", "E1", 20) == ((10, 3, 5), 2, 2, 13, 2),
         "representation policy witness")
    for change, outcome in [
        (Row("Q", "E1", "occupied", 2, 4), "overlapping leaves"),
        (Row("Q", "E1", "occupied", 19, 21), "out of universe"),
        (Row("Q", "E1", "cache", 16, 18), "not a leaf"),
    ]:
        try:
            audit(rows + [change], "Q", "E1", 20)
        except ValueError as error:
            need(str(error) == outcome, "wrong rejection")
        else:
            raise RuntimeError("negative witness accepted")
    print("20 slots = occupied 10 + reserved 3 + explicitly unassigned 5 + unknown 2")
    print("largest declared unassigned extent=3; summary view=13 (not additive); foreign rows=2")
    print("permutation invariant; same unassigned sum with split extents yields largest declared extent=2")
    print("overlap/out-of-universe/unknown-category controls rejected; synthetic ledger only")


if __name__ == "__main__":
    main()
