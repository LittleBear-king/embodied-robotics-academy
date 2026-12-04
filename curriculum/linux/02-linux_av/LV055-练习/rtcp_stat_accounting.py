#!/usr/bin/env python3
"""Paper RTCP accounting on owned, already-admitted synthetic records."""
import argparse
from fractions import Fraction
from itertools import product
import json
import sys
from typing import NamedTuple

BASE = 65534
SENDS = {BASE + i: i * 10 for i in range(8)}
ARRIVALS = (
    (5, 65534), (28, 65536), (35, 65537), (43, 65535),
    (45, 65536), (47, 65537), (52, 65538), (54, 65538), (93, 65540),
)
TIMES = (6, 36, 49, 55, 85, 99)
MAIN = ("receiver-A", "lesson", "source-X", 1)
RATE = 48000
JITTER_TRACE = ((5, 0), (16, 480), (28, 1440), (43, 960))


class Reject(ValueError):
    pass


class Snapshot(NamedTuple):
    key: tuple
    when: int
    high: int
    expected: int
    received: int
    unique: int
    holes: tuple


def require(condition, reason):
    if not condition:
        raise Reject(reason)


def snapshot(when, key=MAIN):
    seqs = [seq for tick, seq in ARRIVALS if tick <= when]
    high = max(seqs, default=BASE - 1)
    distinct = set(seqs)
    return Snapshot(key, when, high, high - BASE + 1, len(seqs), len(distinct),
                    tuple(sorted(set(range(BASE, high + 1)) - distinct)))


def fraction_quanta(expected, lost):
    return 0 if expected == 0 or lost <= 0 else (256 * lost) // expected


def interval(before, after):
    require(before.key[0] == after.key[0], "reporter_identity_mismatch")
    require(before.key[1:] == after.key[1:], "source_epoch_mismatch")
    require(before.when < after.when, "nonincreasing_checkpoint")
    expected = after.expected - before.expected
    received = after.received - before.received
    require(expected >= 0 and received >= 0, "nonmonotone_counters")
    lost = expected - received
    return expected, received, lost, fraction_quanta(expected, lost)


def collect():
    emitted = snapshot(0)
    rows = []
    prior = None
    for t in TIMES:
        current = snapshot(t)
        block = None
        # Educational rule: this source is included if any admitted receipt
        # since its last emitted checkpoint was observed.
        if current.received > emitted.received:
            prior = emitted.when
            block = interval(emitted, current)
            emitted = current
        rows.append([t, current.high, current.expected, current.received,
                     current.expected - current.received, current.unique,
                     current.holes, block])
    return rows, prior


def first_by(seq, cutoff):
    return next((t for t, item in ARRIVALS if t <= cutoff and item == seq), None)


def app(when):
    groups = [[], [], []]
    for seq, sent in SENDS.items():
        deadline = sent + 14
        if when < deadline:
            continue
        first = first_by(seq, when)
        category = 2 if first is None else int(first > deadline)
        groups[category].append(seq)
    return groups


def jitter(samples, rate):
    values = []
    prior = None
    current = Fraction(0)
    for when, timestamp in samples:
        transit = Fraction(when * rate, 1000) - timestamp
        if prior is not None:
            current += (abs(transit - prior) - current) / 16
        prior = transit
        values.append(current)
    return values


def oracle_grid():
    count = 0
    for n in range(2, 7):
        for sequence in product(range(4), repeat=n):
            for cut in range(1, n):
                before = sequence[:cut]
                after = sequence[:n]
                old_slots = set(range(max(before) + 1))
                new_slots = set(range(4)) & set(range(max(after) + 1))
                e = len(new_slots - old_slots)
                r = len(sequence[cut:])
                exact = Fraction(e - r, e) if e and e > r else Fraction(0)
                want = (e, r, e - r, int(exact * 256))
                a = Snapshot(MAIN, cut, max(before), max(before) + 1,
                             cut, len(set(before)), ())
                b = Snapshot(MAIN, n, max(after), max(after) + 1,
                             n, len(set(after)), ())
                require(interval(a, b) == want, "grid_count_or_fraction")
                count += 1
    return count


def evidence():
    rows, prior = collect()
    trace = jitter(JITTER_TRACE, RATE)
    return {
        "samples": rows, "last_prior": prior,
        "send_frontiers": [sum(t <= when for t in SENDS.values()) for when in TIMES],
        "app85": app(85), "app99": app(99),
        "historical_concealments": [
            seq for seq, sent in SENDS.items()
            if sent + 14 <= 99 and first_by(seq, sent + 14) is None
        ],
        "jitter": [str(item) for item in trace],
        "jitter_ms": str(trace[-1] * 1000 / RATE),
        "aggregate": [2, 12, fraction_quanta(12, 2)],
        "grid": oracle_grid(),
    }


def counterexample(name):
    at6, at36, at49, at55, at85, at99 = map(snapshot, TIMES)
    if name == "dedup_receipts":
        require(at49.unique == at49.received, "expected_received_occurrences")
    elif name == "include_tail":
        planned_through99 = sum(t <= 99 for t in SENDS.values())
        require(planned_through99 == at99.expected, "expected_receiver_frontier")
    elif name == "raw_wrap_delta":
        raw_delta = (at36.high % 65536) - (at6.high % 65536)
        require(raw_delta == at36.high - at6.high, "extended_sequence_required")
    elif name == "clamp_cumulative":
        signed_loss = at49.expected - at49.received
        require(max(0, signed_loss) == signed_loss, "signed_cumulative_required")
    elif name == "round_fraction":
        e, _, l, q = interval(at6, at36)
        require((l * 256 + e - 1) // e == q, "fraction_must_truncate")
    elif name == "silent_as_block":
        require(at85.received > at55.received, "no_new_source_data")
    elif name == "zero_as_evidence":
        e, _, _, _ = interval(at36, at49)
        require(e > 0, "no_expected_advance")
    elif name == "cross_generation":
        interval(at55, at99._replace(key=("receiver-A", "lesson", "source-X", 2)))
    elif name == "cross_receiver":
        interval(at55, at99._replace(key=("receiver-B", "lesson", "source-X", 1)))
    elif name == "jitter_sort":
        ordered = sorted(JITTER_TRACE, key=lambda s: s[1])
        require(jitter(ordered, RATE)[-1] == jitter(JITTER_TRACE, RATE)[-1],
                "arrival_order_required")
    elif name == "jitter_as_ms":
        j = jitter(JITTER_TRACE, RATE)[-1]
        require(j == j * 1000 / RATE, "timestamp_unit_conversion_required")
    elif name == "rewrite_playout":
        first = {item: next(t for t, seq in ARRIVALS if seq == item)
                 for item in app(99)[0] + app(99)[1]}
        wrongly_timely = sorted(first)
        require(wrongly_timely == app(99)[0], "historical_deadline_immutable")
    elif name == "average_rates":
        mean_quanta = (fraction_quanta(2, 1) + fraction_quanta(10, 1)) // 2
        require(mean_quanta == fraction_quanta(12, 2), "combine_sufficient_counts")
    elif name == "wrong_prior":
        _, prior = collect()
        require(at85.when == prior, "previous_emitted_snapshot_required")


CASES = {
    "dedup_receipts": (241, "expected_received_occurrences"),
    "include_tail": (242, "expected_receiver_frontier"),
    "raw_wrap_delta": (243, "extended_sequence_required"),
    "clamp_cumulative": (244, "signed_cumulative_required"),
    "round_fraction": (245, "fraction_must_truncate"),
    "silent_as_block": (246, "no_new_source_data"),
    "zero_as_evidence": (247, "no_expected_advance"),
    "cross_generation": (248, "source_epoch_mismatch"),
    "cross_receiver": (249, "reporter_identity_mismatch"),
    "jitter_sort": (250, "arrival_order_required"),
    "jitter_as_ms": (251, "timestamp_unit_conversion_required"),
    "rewrite_playout": (252, "historical_deadline_immutable"),
    "average_rates": (253, "combine_sufficient_counts"),
    "wrong_prior": (254, "previous_emitted_snapshot_required"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--evidence", action="store_true")
    mode.add_argument("--reject", choices=CASES)
    args = parser.parse_args()
    if args.evidence:
        try:
            print(json.dumps(evidence(), sort_keys=True))
            return 0
        except Reject as error:
            print(f"UNVERIFIED: {error}", file=sys.stderr)
            return 70
    status, reason = CASES[args.reject]
    try:
        counterexample(args.reject)
    except Reject as error:
        if str(error) == reason:
            print(f"{args.reject}: {reason}", file=sys.stderr)
            return status
        print(f"UNVERIFIED: {error}", file=sys.stderr)
        return 70
    print(f"UNVERIFIED: {args.reject} was not rejected", file=sys.stderr)
    return 70


if __name__ == "__main__":
    sys.exit(main())
