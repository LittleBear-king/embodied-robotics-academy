from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Record:
    stream: str
    epoch: str
    low: int


def candidates(a, b, modulus, minimum, maximum):
    """Return candidate progression as (first, last, step, count)."""
    if a.stream != b.stream:
        return 'stream_mismatch'
    if not a.epoch or a.epoch != b.epoch:
        return 'epoch_mismatch'
    if modulus < 2 or not (0 <= a.low < modulus and 0 <= b.low < modulus):
        return 'invalid_encoding'
    if maximum is None:
        return 'unknown_bound'
    if not 0 <= minimum <= maximum:
        return 'invalid_bound'
    residue = (b.low - a.low) % modulus
    first_k = max(0, (minimum - residue + modulus - 1) // modulus)
    last_k = (maximum - residue) // modulus
    if first_k > last_k:
        return 'bound_conflict'
    return residue + first_k * modulus, residue + last_k * modulus, modulus, last_k - first_k + 1


@dataclass
class Ledger:
    baseline: Record
    progress: int = 0
    observed: int = 0
    unseen: int = 0

    def accept(self, item, minimum, maximum):
        allowed = candidates(self.baseline, item, 256, minimum, maximum)
        if isinstance(allowed, str):
            return allowed
        first, last, step, count = allowed
        if count != 1:
            return 'ambiguous', allowed
        if first == 0:
            return 'repeat', 0
        self.baseline = item
        self.progress += first
        self.observed += 1
        self.unseen += first - 1
        return 'advance', first


def projection(last_slot):
    source = Record('inspection-A', 'run-1', 42)
    return source, replace(source, low=last_slot % 256)


def run():
    n = 0

    def check(label, actual, expected):
        nonlocal n
        if actual != expected:
            raise AssertionError((label, actual, expected))
        print(f'{label}: {actual}')
        n += 1

    a, same = projection(42)
    check('repeat and one full lost lap project identically', projection(298), (a, same))
    check('repeat and two full lost laps project identically', projection(554), (a, same))
    check('apparently consecutive can hide a lap', projection(43), projection(299))
    check('same low, no independent constraint', candidates(a, same, 256, 0, None), 'unknown_bound')
    check('same low, three possibilities', candidates(a, same, 256, 0, 512), (0, 512, 256, 3))
    check('same low, only zero', candidates(a, same, 256, 0, 100), (0, 0, 256, 1))
    check('same low, only one full lap', candidates(a, same, 256, 250, 270), (256, 256, 256, 1))
    check('consecutive, two possibilities', candidates(*projection(43), 256, 0, 257), (1, 257, 256, 2))
    check('consecutive, just below second possibility', candidates(*projection(43), 256, 0, 256), (1, 1, 256, 1))
    at = lambda low: replace(a, low=low)
    check('normal wrap', candidates(at(254), at(1), 256, 1, 10), (3, 3, 256, 1))
    check('wrapped jump', candidates(at(250), at(5), 256, 1, 40), (11, 11, 256, 1))
    check('uniquely wraps with an extra lap', candidates(at(250), at(5), 256, 260, 290), (267, 267, 256, 1))
    check('second candidate exactly at inclusive maximum', candidates(at(250), at(5), 256, 1, 267), (11, 267, 256, 2))
    check('uniquely moves farther than half a lap', candidates(at(0), at(190), 256, 1, 200), (190, 190, 256, 1))
    check('bound rules out all', candidates(at(250), at(5), 256, 1, 10), 'bound_conflict')
    check('malformed bound', candidates(a, same, 256, 5, 4), 'invalid_bound')
    check('invalid low word', candidates(a, at(256), 256, 0, 512), 'invalid_encoding')
    check('wrong stream', candidates(a, replace(same, stream='inspection-B'), 256, 0, 1), 'stream_mismatch')
    check('wrong epoch', candidates(a, replace(same, epoch='run-2'), 256, 0, 1), 'epoch_mismatch')
    check('unknown epoch', candidates(a, replace(same, epoch=''), 256, 0, 1), 'epoch_mismatch')

    book = Ledger(at(254))
    check('first positive increment', book.accept(at(255), 1, 4), ('advance', 1))
    snapshot = replace(book)
    check('ambiguous replay does not resolve', book.accept(at(255), 0, 256), ('ambiguous', (0, 256, 256, 2)))
    check('no accounting change', book, snapshot)
    check('only proven repeat', book.accept(at(255), 0, 3), ('repeat', 0))
    check('no repeat accounting change', book, snapshot)
    check('wrap advances once bounded', book.accept(at(1), 1, 5), ('advance', 2))
    check('ledger closes', (book.progress, book.observed, book.unseen), (3, 2, 1))
    check('ledger conservation', book.progress, book.observed + book.unseen)

    comparisons = 0
    for low_a in range(8):
        for low_b in range(8):
            for lower in range(25):
                for upper in range(lower, 25):
                    enumerated = [d for d in range(lower, upper + 1) if (low_a + d) % 8 == low_b]
                    actual = candidates(at(low_a), at(low_b), 8, lower, upper)
                    expected = ((enumerated[0], enumerated[-1], 8, len(enumerated))
                                if enumerated else 'bound_conflict')
                    if actual != expected:
                        raise AssertionError((low_a, low_b, lower, upper, actual, expected))
                    comparisons += 1
    check('closed-form cross-check against small-modulus enumeration', comparisons, 20800)
    print(f'PASS: {n} deterministic cases')


if __name__ == '__main__':
    run()
