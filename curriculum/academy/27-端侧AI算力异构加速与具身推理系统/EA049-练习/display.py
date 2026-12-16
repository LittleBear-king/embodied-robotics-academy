"""Paper dashboard; no actions, timers, I/O, or device."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    source: str
    epoch: int
    seq: int
    value: int
    valid: bool = True


class Display:
    def __init__(self):
        self.cache = Sample("paper", 0, 8, 41)
        self.epoch = 0
        self.seen = {}
        self.streak = 0
        self.current = None

    def begin(self, epoch):
        if epoch <= self.epoch:
            raise ValueError("non-increasing epoch")
        self.epoch, self.seen, self.streak, self.current = epoch, {}, 0, None

    def accept(self, row):
        if row.source != "paper" or row.epoch != self.epoch:
            return "foreign"
        if row.seq in self.seen:
            if self.seen[row.seq] != row:
                self.streak, self.current = 0, None
                return "conflict"
            return "duplicate"
        if self.seen and row.seq <= max(self.seen):
            return "out-of-order"
        self.seen[row.seq] = row
        if not row.valid:
            self.streak, self.current = 0, None
            return "invalid"
        self.streak += 1
        if self.streak >= 2:
            self.current = row
            self.cache = row
        return "observed"

    def view(self):
        if self.current is not None:
            return ("fresh", self.current.epoch, self.current.seq, self.current.value, self.streak)
        return ("cached" if self.epoch == 0 else "pending",
                self.cache.epoch, self.cache.seq, self.cache.value, self.streak)


def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def main():
    display = Display()
    need(display.view() == ("cached", 0, 8, 41, 0), "cache")
    display.begin(1)
    need(display.accept(Sample("paper", 0, 9, 99)) == "foreign", "old epoch")
    first = Sample("paper", 1, 2, 53)
    need(display.accept(first) == "observed", "first")
    need(display.accept(first) == "duplicate", "duplicate")
    need(display.view() == ("pending", 0, 8, 41, 1), "first does not refresh")
    need(display.accept(Sample("paper", 1, 3, 58, False)) == "invalid", "invalid")
    need(display.accept(Sample("paper", 1, 1, 60)) == "out-of-order", "out of order")
    need(display.accept(Sample("paper", 1, 4, 61)) == "observed", "renew first")
    need(display.view() == ("pending", 0, 8, 41, 1), "again pending")
    need(display.accept(Sample("paper", 1, 5, 63)) == "observed", "renew second")
    need(display.view() == ("fresh", 1, 5, 63, 2), "fresh witness")
    need(display.accept(Sample("paper", 1, 5, 99)) == "conflict", "conflict")
    need(display.view() == ("pending", 1, 5, 63, 0), "downgrade without erasure")
    display.begin(2)
    need(display.accept(Sample("wrong", 2, 1, 70)) == "foreign", "wrong source")
    need(display.accept(Sample("paper", 1, 6, 80)) == "foreign", "previous epoch")
    need(display.view() == ("pending", 1, 5, 63, 0), "new epoch does not fake freshness")
    print("cached 0:8=41; pending after one sample and duplicates")
    print("invalid resets streak, out-of-order rejected; fresh only at 1:5=63")
    print("conflict returns pending, preserving last accepted display value; new epoch remains pending")
    print("pure offline display semantics; no control, request, timer, device or network")


if __name__ == "__main__":
    main()
