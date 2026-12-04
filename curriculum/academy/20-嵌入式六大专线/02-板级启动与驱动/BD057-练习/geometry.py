"""Paper geometry only: evaluates range labels but changes nothing."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Ledger:
    region_lo: int
    region_hi: int
    page: int | None
    block: int | None

    def __post_init__(self):
        if (any(type(v) is not int for v in (self.region_lo, self.region_hi))
                or not 0 <= self.region_lo < self.region_hi
                or any(v is not None and (type(v) is not int or v <= 0)
                       for v in (self.page, self.block))):
            raise ValueError("expected a valid paper geometry table")


def check(table, start, count, action):
    if (type(start) is not int or type(count) is not int or count <= 0
            or action not in ("mark", "clear")):
        return "invalid"
    end = start + count
    if start < table.region_lo or end > table.region_hi:
        return "outside"
    if action == "mark":
        if table.page is None:
            return "unproved"
        return "fits" if start // table.page == (end - 1) // table.page else "crosses"
    if table.block is None:
        return "unproved"
    return "fits" if start % table.block == 0 and end % table.block == 0 else "unaligned"
