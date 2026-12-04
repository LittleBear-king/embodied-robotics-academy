"""Synthetic boundaries only: this tool evaluates pairings; it does not align audio."""
from dataclasses import dataclass, replace
from fractions import Fraction
from statistics import median

RATE = 16000
LIMIT = 1440 * 16
LABELS = ("speech_start", "phone_edge", "phone_edge", "word_edge", "phone_edge",
          "word_edge", "pause_start", "pause_end", "phone_edge", "speech_end")
REF_MS = (92, 164, 257, 381, 479, 597, 696, 824, 997, 1161)
EST_MS = (80, 168, 252, 381, 482, 605, 694, 830, 1012, 1130)


@dataclass(frozen=True)
class Boundary:
    boundary_id: str
    kind: str
    sample: int
    asset: str = "synthetic-segment-v1"
    axis: str = "source-sample-zero"
    rate: int = RATE


def fixture(values):
    return tuple(Boundary(f"B{i:02}", kind, t * 16)
                 for i, (kind, t) in enumerate(zip(LABELS, values), 1))


def by_id(rows):
    out = {}
    for row in rows:
        if row.boundary_id in out:
            raise ValueError("duplicate boundary")
        if (type(row.sample) is not int or not 0 <= row.sample <= LIMIT or
                type(row.rate) is not int or row.rate <= 0):
            raise ValueError("invalid sample/rate")
        out[row.boundary_id] = row
    return out


def compare(reference, estimate):
    left, right = by_id(reference), by_id(estimate)
    if set(left) != set(right) or not left:
        raise ValueError("unpaired boundaries")
    pairs = []
    baseline_axis = (reference[0].asset, reference[0].axis, reference[0].rate)
    for key in sorted(left):
        a, b = left[key], right[key]
        if (a.asset, a.axis, a.rate) != baseline_axis or (b.asset, b.axis, b.rate) != baseline_axis:
            raise ValueError("incompatible clock/asset")
        if b.kind != a.kind:
            raise ValueError("incompatible boundary kind")
        pairs.append((a, b, Fraction(1000 * (b.sample - a.sample), a.rate)))
    for side in (0, 1):
        if any(p[side].sample >= q[side].sample for p, q in zip(pairs, pairs[1:])):
            raise ValueError("nonmonotonic synthetic sequence")
    return pairs


def audit():
    ref, est = fixture(REF_MS), fixture(EST_MS)
    pairs = compare(ref, est)
    assert pairs == compare(ref[::-1], est[::-1])
    assert pairs == compare(ref, est[::-1])
    errors = [e for _, _, e in pairs]
    assert errors == [-12, 4, -5, 0, 3, 8, -2, 6, 15, -31]
    assert sum(errors)/len(errors) == Fraction(-7, 5)
    assert median(errors) == Fraction(3, 2)
    assert median(map(abs, errors)) == Fraction(11, 2)
    assert max(pairs, key=lambda r: abs(r[2]))[0].boundary_id == "B10"
    for bad, msg in (
        (est[:-1], "unpaired boundaries"),
        (est + (est[0],), "duplicate boundary"),
        ((replace(est[0], axis="trimmed"),) + est[1:], "incompatible clock/asset"),
        ((replace(est[0], rate=8000),) + est[1:], "incompatible clock/asset"),
        ((replace(est[0], asset="wrong-clip"),) + est[1:], "incompatible clock/asset"),
        ((replace(est[0], kind="phone_edge"),) + est[1:], "incompatible boundary kind"),
        ((replace(est[0], sample=-1),) + est[1:], "invalid sample/rate"),
        ((replace(est[0], sample=est[1].sample+1),) + est[1:], "nonmonotonic synthetic sequence"),
    ):
        try:
            compare(ref, bad)
        except ValueError as error:
            assert str(error) == msg, error
        else:
            raise AssertionError("invalid pairing accepted")
    return pairs


if __name__ == "__main__":
    pairs = audit()
    print("SYNTHETIC ONLY - no audio, no aligner, no human labels")
    print("boundary\tkind\tref_ms\test_ms\terror_ms")
    for a, b, e in pairs:
        print(a.boundary_id, a.kind, Fraction(1000*a.sample, a.rate),
              Fraction(1000*b.sample, b.rate), e, sep="\t")
    es = [e for _, _, e in pairs]
    worst = max(abs(e) for e in es)
    ids = ",".join(a.boundary_id for a, _, e in pairs if abs(e) == worst)
    print(f"n={len(es)} signed_mean_ms={float(sum(es)/len(es)):.1f} "
          f"signed_median_ms={float(median(es)):.1f} "
          f"median_abs_ms={float(median(map(abs,es))):.1f} worst_ids={ids} worst_abs_ms={worst}")
    print("checks passed")
