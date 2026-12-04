"""Stream timing fixtures: synthetic metadata, no audio or device access."""
from dataclasses import dataclass, replace
from fractions import Fraction

RATE = 16000
TOTAL = 480


@dataclass(frozen=True)
class Chunk:
    start: int
    frames: int
    arrival_ms: int
    generation: int = 1
    rate: int = RATE


@dataclass(frozen=True)
class Anchor:
    sample: int
    present_ms: int
    generation: int = 1
    rate: int = RATE
    kind: str = "synthetic_presentation"


def replay(chunks, anchor):
    if anchor is not None and (
        anchor.generation != 1 or anchor.rate != RATE or
        anchor.kind != "synthetic_presentation" or
        type(anchor.sample) is not int or type(anchor.present_ms) is not int or
        not 0 <= anchor.sample < TOTAL
    ):
        raise ValueError("bad presentation anchor")
    chunks = tuple(chunks)
    if any(type(c.arrival_ms) is not int or type(c.start) is not int or
           type(c.frames) is not int for c in chunks):
        raise ValueError("invalid chunk field type")
    incoming = sorted(chunks, key=lambda c: c.arrival_ms)
    spans, hold, emitted, trace = [], {}, [], []
    watermark = 0
    for c in incoming:
        end = c.start + c.frames
        if c.generation != 1 or c.rate != RATE or not (0 <= c.start < end <= TOTAL):
            raise ValueError("invalid chunk identity or span")
        if any(c.start < right and end > left for left, right in spans):
            raise ValueError("overlapping chunk")
        spans.append((c.start, end))
        hold[c.start] = c
        now = c.arrival_ms
        released = []
        while watermark in hold:
            item = hold.pop(watermark)
            target = None if anchor is None else (
                anchor.present_ms + Fraction(1000 * (item.start - anchor.sample), RATE))
            status = "unknown_anchor" if target is None else (
                "late_no_replay" if now > target else "planned")
            emitted.append((item.start, item.arrival_ms, now, target, status))
            released.append(item.start)
            watermark += item.frames
        trace.append((c.start, now, tuple(released), watermark))
    return trace, emitted, tuple(sorted(hold))


def delays(enqueue, mouth, presented=None):
    if len(enqueue) != len(mouth) or (presented is not None and len(presented) != len(mouth)):
        raise ValueError("unpaired observations")
    queue_gap = tuple(b-a for a,b in zip(enqueue, mouth))
    actual_gap = None if presented is None else tuple(b-a for a,b in zip(presented, mouth))
    return queue_gap, actual_gap


def audit():
    normal = (Chunk(0,160,84), Chunk(160,160,86), Chunk(320,160,89))
    shuffled = (Chunk(0,160,84), Chunk(160,160,89), Chunk(320,160,82))
    anchor = Anchor(0, 100)
    straight = replay(normal, anchor)
    swapped = replay(shuffled, anchor)
    no_anchor = replay(shuffled, None)
    assert tuple(x[0] for x in swapped[0]) == (320, 0, 160)
    assert swapped[0][0] == (320, 82, (), 0)
    assert swapped[0][-1] == (160, 89, (160, 320), 480)
    for result in (straight, swapped):
        assert [r[0] for r in result[1]] == [0, 160, 320]
        assert [r[3] for r in result[1]] == [100, 110, 120]
        assert all(r[4] == "planned" for r in result[1])
    assert [r[1] for r in straight[1]] != [r[1] for r in swapped[1]]
    assert [r[2] for r in swapped[1]] == [84, 89, 89]
    assert all(r[3:] == (None, "unknown_anchor") for r in no_anchor[1])
    translated = replay(shuffled, Anchor(160, 110))
    assert translated == swapped
    shifted = replay(shuffled, Anchor(0, 105))
    assert [r[3] for r in shifted[1]] == [105, 115, 125]
    late = replay((shuffled[0], replace(shuffled[1], arrival_ms=118), shuffled[2]), anchor)
    assert [r[4] for r in late[1]] == ["planned", "late_no_replay", "planned"]
    gap = replay((shuffled[0], shuffled[2]), anchor)
    assert [r[0] for r in gap[1]] == [0] and gap[2] == (320,)
    for bad, bound in (
        (shuffled + (Chunk(150,10,91),), anchor),
        ((replace(shuffled[0], frames=0),), anchor),
        ((replace(shuffled[0], generation=2),), anchor),
        (shuffled, replace(anchor, kind="enqueue")),
        (shuffled, replace(anchor, generation=2)),
    ):
        try:
            replay(bad, bound)
        except ValueError:
            continue
        raise AssertionError("invalid stream entry accepted")
    actual = (100, 60100, 120100)
    a = ((80, 60060, 120040), (110, 60110, 120110))
    b = ((80, 60080, 120080), (110, 60130, 120150))
    assert delays(*a, actual) == ((30, 50, 70), (10, 10, 10))
    assert delays(*b, actual) == ((30, 50, 70), (10, 30, 50))
    assert delays(*a) == delays(*b) == ((30, 50, 70), None)
    return swapped, no_anchor, late, gap, delays(*a, actual), delays(*b, actual)


if __name__ == "__main__":
    swapped, no_anchor, late, gap, a, b = audit()
    print("SYNTHETIC METADATA ONLY")
    for line in swapped[0]:
        print("arrival: start, arrival_ms, released, watermark =", line)
    for name, run in (("shuffled", swapped), ("no_anchor", no_anchor), ("late", late), ("gap", gap)):
        print(name)
        for start, arrival, ready, target, status in run[1]:
            print(f"  sample={start} arrival_ms={arrival} ready_ms={ready} "
                  f"target_ms={target} status={status}")
        print("  held samples:", run[2])
    print("A queue-to-mouth and presented-to-mouth:", a)
    print("B queue-to-mouth and presented-to-mouth:", b)
    print("without presentation evidence: presented-to-mouth unknown")
    print("checks passed")
