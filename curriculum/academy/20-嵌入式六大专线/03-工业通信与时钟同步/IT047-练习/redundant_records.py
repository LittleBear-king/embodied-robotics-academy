from dataclasses import dataclass, field, replace
from itertools import permutations

M, BACK, AHEAD = 16, 3, 4
KNOWN = {"joint", "camera"}
PATHS = {"A", "B"}


@dataclass(frozen=True)
class Row:
    flow: str
    epoch: int
    raw: int
    path: str
    value: str
    valid: bool = True


@dataclass
class State:
    epoch: int
    first: int
    high: int
    seen: dict = field(default_factory=dict)


class Ledger:
    def __init__(self):
        self.flows = {}

    def open(self, flow, epoch, first):
        old = self.flows.get(flow)
        if (flow not in KNOWN or min(epoch, first) < 0
                or (old is not None and epoch <= old.epoch)):
            return False
        self.flows[flow] = State(epoch, first, first - 1)
        return True

    def add(self, row):
        if row.flow not in KNOWN:
            return "UNKNOWN_FLOW", None
        if row.path not in PATHS or row.valid is not True:
            return "INVALID_INPUT", None
        if type(row.raw) is not int or not 0 <= row.raw < M:
            return "INVALID_SEQUENCE", None
        s = self.flows.get(row.flow)
        if s is None or row.epoch > s.epoch:
            return "NO_EPOCH", None
        if row.epoch < s.epoch:
            return "OLD_EPOCH", None
        d = (row.raw - s.high) % M
        if d == M // 2:
            return "AMBIGUOUS", None
        d = d - M if d > M // 2 else d
        n = s.high + d
        if d > AHEAD:
            return "FORWARD_OUTSIDE", None
        if d < -BACK or n < s.first:
            return "HISTORY_OUTSIDE", None
        if n in s.seen:
            return ("DUPLICATE" if s.seen[n] == row.value else "CONFLICT"), n
        status = "FIRST_LATE" if n < s.high else "FIRST"
        s.high = max(s.high, n)
        s.seen = {k: v for k, v in s.seen.items() if k >= s.high - BACK}
        s.seen[n] = row.value
        return status, n


def main():
    fixed = 0

    def eq(got, want):
        nonlocal fixed
        assert got == want, (got, want)
        fixed += 1

    def row(n, **kw):
        return replace(Row("joint", 1, n, "A", "calm"), **kw)

    d = Ledger()
    eq(d.add(row(13)), ("NO_EPOCH", None))
    eq(d.open("joint", 1, 13), True)
    eq(d.add(row(12)), ("HISTORY_OUTSIDE", None))
    eq(d.add(row(13, valid=False)), ("INVALID_INPUT", None))
    eq(d.flows["joint"].high, 12)
    eq(d.add(row(13)), ("FIRST", 13))
    eq(d.add(row(13, path="B")), ("DUPLICATE", 13))
    eq(d.open("joint", 1, 13), False)
    eq(d.add(row(15)), ("FIRST", 15))
    eq(d.add(row(14, path="B")), ("FIRST_LATE", 14))
    eq(d.add(row(0)), ("FIRST", 16))
    eq(d.add(row(0, path="B", value="changed")), ("CONFLICT", 16))
    eq(d.add(row(0, path="B")), ("DUPLICATE", 16))
    eq(d.add(row(13, path="B")), ("DUPLICATE", 13))
    eq(d.add(row(8)), ("AMBIGUOUS", None))
    eq(d.add(row(5)), ("FORWARD_OUTSIDE", None))
    eq(d.add(row(16)), ("INVALID_SEQUENCE", None))
    eq(d.add(row(1, path="C")), ("INVALID_INPUT", None))
    eq(d.add(row(1, flow="other")), ("UNKNOWN_FLOW", None))
    eq(d.add(row(1, epoch=2)), ("NO_EPOCH", None))
    eq(sorted(d.flows["joint"].seen), [13, 14, 15, 16])
    eq(d.add(row(1)), ("FIRST", 17))
    eq(d.add(row(13)), ("HISTORY_OUTSIDE", None))
    eq(d.add(row(5)), ("FIRST", 21))
    eq(d.add(row(2, path="B")), ("FIRST_LATE", 18))
    eq(d.add(row(2)), ("DUPLICATE", 18))
    eq(d.open("camera", 1, 0), True)
    eq(d.add(row(0, flow="camera")), ("FIRST", 0))
    eq(d.open("joint", 2, 0), True)
    eq(d.add(row(0)), ("OLD_EPOCH", None))
    eq(d.add(row(0, epoch=2)), ("FIRST", 0))
    eq(d.add(row(0, flow="camera", path="B")), ("DUPLICATE", 0))
    eq(d.open("joint", 1, 0), False)
    eq(d.flows["joint"].high, 0)

    variations = 0
    for first in (0, 13, 14, 15, 16):
        copies = [(n, path) for n in range(first, first+3) for path in ("A", "B")]
        for order in permutations(copies):
            d = Ledger()
            assert d.open("joint", 1, first)
            delivered = set()
            for n, path in order:
                status, decoded = d.add(row(n % M, path=path))
                assert decoded == n
                assert status in (("DUPLICATE",) if n in delivered else ("FIRST", "FIRST_LATE"))
                delivered.add(n)
                assert len(d.flows["joint"].seen) <= BACK + 1
            assert delivered == set(range(first, first+3))
            variations += 1
    print(f"PASS: {fixed} fixed checks, {variations} valid replica orders")


if __name__ == "__main__":
    main()
