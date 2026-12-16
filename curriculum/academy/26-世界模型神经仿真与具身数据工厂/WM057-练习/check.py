"""Invented paper-ledger frames only. No external inputs or services."""
from bisect import bisect_left
from dataclasses import dataclass, replace
from hashlib import sha256

SOURCE = (
    ("red", 0, 0, "maple"), ("red", 0, 1, "pine"),
    ("red", 4, 0, "fern"), ("red", 9, 0, "moss"),
    ("blue", -2, 0, "sky"), ("blue", 3, 0, "ink"),
    ("blue", 4, 0, "rain"), ("blue", 10, 0, "lake"),
)


def demand(cond, why):
    if not cond:
        raise ValueError(why)


def digest(payload):
    return sha256(payload).hexdigest()


def frame(raw):
    return ("|".join(map(str, raw)) + "\n").encode("ascii")


@dataclass(frozen=True)
class Ref:
    key: tuple
    shard: str
    offset: int
    length: int
    checksum: str
    start: int


def pack(raw, width):
    groups = {}
    for row in raw:
        groups.setdefault((row[0], row[1] // width), []).append(row)
    blobs, refs = {}, []
    for (stream, bucket), group in sorted(groups.items()):
        ordered = sorted(group, key=lambda x: x[:3])
        block = b"".join(map(frame, ordered))
        shard = digest(block)
        blobs[shard] = block
        offset = 0
        for row in ordered:
            piece = frame(row)
            refs.append(Ref(row[:3], shard, offset, len(piece), digest(piece), bucket * width))
            offset += len(piece)
    return blobs, refs


def validate(blobs, refs, source, width):
    expected = {r[:3]: frame(r) for r in source}
    demand(len(expected) == len(source), "duplicate original")
    owned, slots = set(), {}
    for ref in refs:
        demand(ref.key in expected and ref.key not in owned, "orphan or duplicate key")
        owned.add(ref.key)
        demand(ref.shard in blobs, "orphan shard")
        block = blobs[ref.shard]
        demand(digest(block) == ref.shard, "wrong shard digest")
        stop = ref.offset + ref.length
        demand(0 <= ref.offset < stop <= len(block), "range")
        piece = block[ref.offset:stop]
        demand(digest(piece) == ref.checksum and piece == expected[ref.key], "wrong record")
        demand(ref.start == ref.key[1] // width * width, "wrong periodic bucket")
        slots.setdefault(ref.shard, []).append((ref.offset, stop, ref.key[0], ref.start))
    demand(owned == set(expected), "missing original")
    demand(set(slots) == set(blobs), "unreferenced shard")
    for name, intervals in slots.items():
        pos, groups = 0, set()
        for lo, hi, stream, start in sorted(intervals):
            demand(lo == pos, "overlap or gap")
            groups.add((stream, start))
            pos = hi
        demand(pos == len(blobs[name]) and len(groups) == 1, "partition drift")


def index(refs, source, stream, left, right):
    ordered = sorted((r.key[1], r.key[2], r) for r in refs if r.key[0] == stream)
    ticks = [r[0] for r in ordered]
    lo, hi = bisect_left(ticks, left), bisect_left(ticks, right)
    return sorted(r.key for _, _, r in ordered[lo:hi])


def scan(source, stream, left, right):
    return sorted(r[:3] for r in source if r[0] == stream and left <= r[1] < right)


def rejected(f):
    try:
        f()
    except ValueError:
        return
    raise RuntimeError("negative accepted")


def main():
    n = 0
    for width in range(1, 10):
        blobs, refs = pack(SOURCE, width)
        validate(blobs, refs, SOURCE, width)
        for stream in ("red", "blue"):
            for left in range(-4, 13):
                for right in range(left, 14):
                    demand(index(refs, SOURCE, stream, left, right) == scan(SOURCE, stream, left, right),
                           "index vs quiet full scan")
                    n += 1
    blobs, refs = pack(SOURCE, 4)
    one = refs[0]
    negatives = (
        (blobs, refs + [one]),
        (blobs, refs[1:]),
        (blobs, [replace(one, shard="missing")] + refs[1:]),
        (blobs, [replace(one, offset=one.offset + 1)] + refs[1:]),
        ({**blobs, one.shard: b"x" + blobs[one.shard][1:]}, refs),
        (blobs, [replace(one, start=one.start + 4)] + refs[1:]),
        ({**blobs, digest(b"orphan"): b"orphan"}, refs),
    )
    for b, r in negatives:
        rejected(lambda: validate(b, r, SOURCE, 4))
    print("range comparisons", n)
    print("red [0,4) then [4,8)", index(refs, SOURCE, "red", 0, 4), index(refs, SOURCE, "red", 4, 8))
    print("negative controls", len(negatives))


if __name__ == "__main__":
    main()
