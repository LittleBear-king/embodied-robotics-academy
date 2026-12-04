"""Paper-only byte comparison. No hardware, I/O, or write planning."""
from dataclasses import dataclass
from itertools import product

@dataclass(frozen=True)
class Snapshot:
    generation: int
    phase: str
    word: int
    known: int

def byte(x):
    if type(x) is not int or not 0 <= x < 256:
        raise ValueError("invalid byte")
    return x

def delta(left, right, mask):
    return (byte(left) ^ byte(right)) & byte(mask)

def inspect(default, target, mask, snapshot):
    change = delta(default, target, mask)
    if snapshot is None:
        return change, 0, mask, "UNKNOWN"
    if snapshot.generation != 2 or snapshot.phase != "settled":
        return change, 0, mask, "STALE"
    mismatch = delta(snapshot.word, target, byte(snapshot.known) & mask)
    unknown = mask & ~snapshot.known
    status = "DIFF" if mismatch else "UNKNOWN" if unknown else "MATCH"
    return change, mismatch, unknown, status

def require(got, want):
    if got != want:
        raise AssertionError((got, want))

D, T, M = 0x84, 0xA8, 0x3C
def shot(word, known=255, generation=2, phase="settled"):
    return Snapshot(generation, phase, word, known)

examples = [
    ("match", shot(0xA9), (44, 0, 0, "MATCH")),
    ("default-only", shot(0x84), (44, 44, 0, "DIFF")),
    ("reserved-only", shot(0x69), (44, 0, 0, "MATCH")),
    ("missing-bit", shot(0xA8, 0xF7), (44, 0, 8, "UNKNOWN")),
    ("partial-diff", shot(0xA4, 0xF7), (44, 4, 8, "DIFF")),
    ("old-copy", shot(0xA8, generation=1), (44, 0, 60, "STALE")),
    ("early-copy", shot(0xA8, phase="draft"), (44, 0, 60, "STALE")),
    ("no-copy", None, (44, 0, 60, "UNKNOWN")),
]
for label, sample, expected in examples:
    actual = inspect(D, T, M, sample)
    require(actual, expected)
    print(label, *actual)

# Independent per-position ternary audit: absent, known zero, known one.
count = 0
for states in product(range(3), repeat=8):
    observed = known = mismatch = unknown = 0
    for pos, state in enumerate(states):
        place = 2 ** pos
        if state:
            known += place
        if state == 2:
            observed += place
        if pos not in (2, 3, 4, 5):
            continue
        if not state:
            unknown += place
        elif (state - 1) != (1 if pos in (3, 5) else 0):
            mismatch += place
    expected = (44, mismatch, unknown,
                "DIFF" if mismatch else "UNKNOWN" if unknown else "MATCH")
    require(inspect(D, T, M, shot(observed, known)), expected)
    count += 1
for wrong in (-1, 256, True, "a8"):
    try:
        inspect(D, T, M, shot(wrong))
    except ValueError:
        pass
    else:
        raise AssertionError(wrong)
print(f"PASS {len(examples)} fixed, {count} independent, 4 invalid")
