#!/usr/bin/env python3
"""Synthetic RTP timestamp clocks; no headers, sockets, hardware, clock or media input."""
import argparse
from collections import namedtuple
from fractions import Fraction
import json
import sys

M = 1 << 32
A, V = ("audio-A", "G0", 96), ("video-B", "G0", 96)
AXIS = "synthetic-reference-ms"
Clock = namedtuple("Clock", "rate origin")
Anchor = namedtuple("Anchor", "key raw reference_ms axis")
Packet = namedtuple("Packet", "seq send ingress adopt")
Unit = namedtuple("Unit", "name key source_elapsed_ms deadline packets")
CLOCKS = {A: Clock(48000, M - 960), V: Clock(90000, M - 3600)}
ANCHORS = {A: Anchor(A, M - 960, 1000, AXIS), V: Anchor(V, M - 3600, 1040, AXIS)}
PLAN = (
    Unit("A0", A, 0, 30, (Packet(900, 2, (12,), 14),)),
    Unit("A1", A, 20, 50, (Packet(901, 22, (31,), 33),)),
    Unit("A2", A, 40, 70, (Packet(902, 42, (201,), 203),)),
    Unit("A3", A, 60, 90, (Packet(903, 62, (68,), 72),)),
    Unit("A4", A, 80, 110, ()),
    Unit("A5", A, 100, 130, (Packet(904, 102, (108, 112), 109),)),
    Unit("V0", V, 0, 80, (Packet(100, 44, (52,), 60), Packet(101, 45, (59,), 61))),
    Unit("V1", V, 40, 120, (Packet(102, 84, (91,), 92), Packet(103, 85, (), None))),
    Unit("V2", V, 80, 160, (Packet(104, 124, (141,), 143), Packet(105, 125, (139,), 140))),
    Unit("V3", V, 120, 200, (Packet(106, 164, (169,), 170),)),
)


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


def make_ts(c, local_ms):
    product = local_ms * c.rate
    need(product % 1000 == 0, "fixture_ms_not_on_media_grid")
    return (c.origin + product // 1000) % M


def ticks_near(raw, raw_origin):
    need(all(type(n) is int and 0 <= n < M for n in (raw, raw_origin)), "timestamp_domain")
    d = (raw - raw_origin) % M
    if d == M // 2:
        return None
    return d if d < M // 2 else d - M


def ms_from_ticks(ticks, rate):
    need(type(rate) is int and rate > 0, "rate_not_positive")
    return Fraction(ticks * 1000, rate)


def simple(n):
    return None if n is None else n.numerator if n.denominator == 1 else str(n)


def position(key, raw, anchor):
    c = CLOCKS.get(key)
    if c is None:
        return {"local_ms": None, "reference_ms": None, "status": "RATE_UNDECLARED"}
    ticks = ticks_near(raw, c.origin)
    if ticks is None:
        return {"local_ms": None, "reference_ms": None, "status": "HALF_RANGE_UNRESOLVED"}
    local = simple(ms_from_ticks(ticks, c.rate))
    if anchor is None:
        return {"local_ms": local, "reference_ms": None, "status": "REFERENCE_UNAVAILABLE"}
    if anchor.key != key:
        return {"local_ms": local, "reference_ms": None, "status": "REFERENCE_KEY_MISMATCH"}
    if anchor.axis != AXIS:
        return {"local_ms": local, "reference_ms": None, "status": "REFERENCE_AXIS_MISMATCH"}
    extra = ticks_near(raw, anchor.raw)
    if extra is None:
        return {"local_ms": local, "reference_ms": None, "status": "HALF_RANGE_UNRESOLVED"}
    return {"local_ms": local, "reference_ms": simple(ms_from_ticks(extra, c.rate) + anchor.reference_ms),
            "status": "MAPPED_IN_SYNTHETIC_AXIS"}


def hidden(t, gaps):
    return any(a <= t < z for a, z in gaps)


def packet_state(h, p, deadline, gaps):
    visible_ingress = [x for x in p.ingress if x <= h and not hidden(x, gaps)]
    taken = p.adopt if p.adopt is not None and p.adopt <= h else None
    if taken is not None:
        label = "ON_TIME" if taken <= deadline else "LATE"
    elif visible_ingress:
        label = "INGRESS_SEEN_NOT_ADOPTED"
    elif any(a <= h and z > p.send for a, z in gaps):
        label = "INGRESS_COVERAGE_INCOMPLETE"
    else:
        label = "NOT_SEEN_BY_CUT"
    return {"egress_ms": p.send, "ingress_ms": visible_ingress[0] if visible_ingress else None,
            "ingress_reports": visible_ingress, "adopt_ms": taken, "status": label,
            "deadline_met": True if label == "ON_TIME" else False if h >= deadline else None}


def trace(h, gaps=()):
    units, packets, events = {}, {}, []
    for u in PLAN:
        c = CLOCKS[u.key]
        raw_ts = make_ts(c, u.source_elapsed_ms)
        t = position(u.key, raw_ts, ANCHORS[u.key])
        need(t["local_ms"] == u.source_elapsed_ms and isinstance(t["reference_ms"], int),
             "independent_source_time_disagrees")
        plan_rows = []
        need(t["reference_ms"] <= 1000 + u.deadline, "deadline_before_sample")
        for p in u.packets:
            need(p.send + 1000 >= t["reference_ms"] and all(r >= p.send for r in p.ingress),
                 "synthetic_time_order")
            need(p.adopt is None or (p.ingress and p.adopt >= p.ingress[0]), "adoption_before_ingress")
            need(p.seq not in packets and p.send <= h, "fixture_unique_egress_within_horizon")
            r = packet_state(h, p, u.deadline, gaps)
            r.update(unit=u.name, stream=u.key[0], generation=u.key[1], pt=u.key[2],
                     seq=p.seq, raw_ts=raw_ts, clock_hz=c.rate)
            packets[p.seq] = r
            plan_rows.append(r)
            events.append({"ms": p.send, "event": "EGRESS", "seq": p.seq})
            for ordinal, x in enumerate(r["ingress_reports"]):
                events.append({"ms": x, "event": "INGRESS" if ordinal == 0 else "DUPLICATE_INGRESS",
                               "seq": p.seq})
            if r["adopt_ms"] is not None:
                events.append({"ms": r["adopt_ms"], "event": "ADOPT", "seq": p.seq})
        complete = bool(plan_rows) and all(p["adopt_ms"] is not None for p in plan_rows)
        ready = max(p["adopt_ms"] for p in plan_rows) if complete else None
        status = ("NO_EMISSION_BY_PLAN" if not plan_rows else
                  "INCOMPLETE_AT_CUT" if not complete else
                  "COMPLETE_ON_TIME" if ready <= u.deadline else "COMPLETE_LATE")
        units[u.name] = {**t, "mapping_status": t["status"], "status": status, "raw_ts": raw_ts,
                         "clock_hz": c.rate, "pt": u.key[2], "stream": u.key[0], "generation": u.key[1],
                         "deadline_ms": u.deadline, "adopt_ms": ready,
                         "planned_seqs": [p.seq for p in u.packets],
                         "unadopted_seqs": [p["seq"] for p in plan_rows if p["adopt_ms"] is None]}
    nominal_order = {"EGRESS": 0, "INGRESS": 1, "DUPLICATE_INGRESS": 1, "ADOPT": 2}
    events.sort(key=lambda x: (x["ms"], nominal_order[x["event"]], x["seq"]))
    s = {"planned_units": len(units), "sent_packets": len(packets),
         "ingress_unique": sum(bool(r["ingress_reports"]) for r in packets.values()),
         "adopted_unique": sum(r["adopt_ms"] is not None for r in packets.values()),
         "on_time_packets": sum(r["status"] == "ON_TIME" for r in packets.values()),
         "late_packets": sum(r["status"] == "LATE" for r in packets.values()),
         "duplicate_ingress": sum(max(0, len(r["ingress_reports"]) - 1) for r in packets.values()),
         "complete_units": sum(r["adopt_ms"] is not None for r in units.values())}
    need(s["adopted_unique"] == s["on_time_packets"] + s["late_packets"], "adopted_partition")
    return {"cut_inclusive_ms": h, "capture_gaps_half_open_ms": [list(r) for r in gaps],
            "clock_scope": ["stream", "generation", "payload_type"], "reference_zero_ms": 1000,
            "units": units, "packets": {str(k): v for k, v in packets.items()},
            "summary": s, "timeline": events}


def exact_cases():
    n = 0
    for origin in (0, 1, M - 1, M - 900):
        for rate in (8000, 48000, 90000):
            unit_seconds = Fraction(1, rate)
            for known in range(-120, 121):
                raw = (origin + known) & (M - 1)
                measured = ticks_near(raw, origin)
                need(measured == known and ms_from_ticks(measured, rate) / 1000 ==
                     known * unit_seconds, "exact_clock_oracle")
                n += 1
    return n


def evidence(full=True):
    base, later = trace(190), trace(210)
    mark = base["units"]["A1"]["raw_ts"]
    a = ANCHORS[A]
    old = Anchor((A[0], "G-old", A[2]), a.raw, a.reference_ms, AXIS)
    foreign = Anchor(A, a.raw, a.reference_ms, "different-reference")
    pairs = (later["packets"]["903"], later["packets"]["902"])
    need(pairs[0]["ingress_ms"] < pairs[1]["ingress_ms"], "selected_arrival_order")
    opposite = ticks_near(pairs[1]["raw_ts"], pairs[0]["raw_ts"])
    return {"at_190": base, "at_210": later, "masked_190": trace(190, ((90, 93),)),
            "scope_checks": {
                "unknown_pt": position((A[0], A[1], 97), mark, a)["status"],
                "old_generation": position(old.key, mark, a)["status"],
                "missing_common": position(A, mark, None),
                "other_axis": position(A, mark, foreign)["status"],
                "half": position(A, (CLOCKS[A].origin + M // 2) % M, a)["status"],
                "opposite_order_ms": simple(ms_from_ticks(opposite, CLOCKS[A].rate)),
                "same_9000_ms": {"audio": simple(ms_from_ticks(9000, CLOCKS[A].rate)),
                                 "video": simple(ms_from_ticks(9000, CLOCKS[V].rate))}},
            "stale_anchor": position(A, mark, old),
            "exact_arithmetic_cases": exact_cases() if full else None}


NAMES = ("tick-is-ms", "pt-is-global", "pcm-rate-substitute", "same-timestamp-duplicate",
         "timestamp-gap-is-loss", "receive-is-sampling", "compare-raw-cross-source",
         "old-anchor-reuse", "no-anchor-means-zero", "half-is-direction",
         "incomplete-frame-is-complete", "silence-is-permanent", "reorder-negative-is-loss")


def reject(key, d):
    a, y, m, scope = (d[k] for k in ("at_190", "at_210", "masked_190", "scope_checks"))
    p, u = a["packets"], a["units"]
    rules = (
        (241, "TICKS_REQUIRE_PAYLOAD_CLOCK",
         scope["same_9000_ms"] == {"audio": "375/2", "video": 100}),
        (242, "PAYLOAD_TYPE_SCOPE_REQUIRED", u["A0"]["pt"] == u["V0"]["pt"]
         and u["A0"]["clock_hz"] != u["V0"]["clock_hz"] and scope["unknown_pt"] == "RATE_UNDECLARED"),
        (243, "RTP_CLOCK_NOT_PCM_RATE", ms_from_ticks(960, 16000) != u["A1"]["local_ms"]),
        (244, "PACKET_ID_NOT_MEDIA_TIME", p["100"]["raw_ts"] == p["101"]["raw_ts"]
         and p["100"]["seq"] != p["101"]["seq"] and u["V0"]["status"] == "COMPLETE_ON_TIME"),
        (245, "EMISSION_LEDGER_REQUIRED", p["904"]["seq"] - p["903"]["seq"] == 1 and
         ticks_near(p["904"]["raw_ts"], p["903"]["raw_ts"]) == 1920 and
         u["A4"]["status"] == "NO_EMISSION_BY_PLAN"),
        (246, "ARRIVAL_NOT_MEDIA_REFERENCE", y["units"]["A2"]["reference_ms"] == u["V0"]["reference_ms"]
         and y["packets"]["902"]["ingress_ms"] != p["100"]["ingress_ms"]),
        (247, "PER_SOURCE_ORIGINS_REQUIRED", u["A1"]["raw_ts"] == u["V1"]["raw_ts"] == 0
         and u["A1"]["reference_ms"] != u["V1"]["reference_ms"]),
        (248, "REFERENCE_DOMAIN_AND_GENERATION_REQUIRED", d["stale_anchor"]["reference_ms"] is None
         and d["stale_anchor"]["status"] == "REFERENCE_KEY_MISMATCH"
         and scope["other_axis"] == "REFERENCE_AXIS_MISMATCH"),
        (249, "LOCAL_DURATION_NOT_COMMON_ORIGIN", scope["missing_common"]["local_ms"] == 20
         and scope["missing_common"]["reference_ms"] is None),
        (250, "HALF_RANGE_AMBIGUOUS", scope["half"] == "HALF_RANGE_UNRESOLVED"),
        (251, "ALL_PLANNED_PARTS_REQUIRED", u["V1"]["status"] == "INCOMPLETE_AT_CUT"
         and u["V1"]["unadopted_seqs"] == [103] and p["102"]["status"] == "ON_TIME"),
        (252, "OBSERVATION_BOUNDARY_NOT_PERMANENT", p["902"]["status"] == "NOT_SEEN_BY_CUT"
         and y["packets"]["902"]["status"] == "LATE"
         and m["packets"]["902"]["status"] == "INGRESS_COVERAGE_INCOMPLETE"),
        (253, "NEGATIVE_DELTA_NOT_MISSING_PACKET", scope["opposite_order_ms"] == -20
         and y["packets"]["902"]["adopt_ms"] == 203),
    )
    code, why, proof = rules[NAMES.index(key)]
    need(proof, f"{key}: missing counterexample")
    print(f"{key}: {why}")
    return code


def main():
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence", action="store_true")
    g.add_argument("--reject", choices=NAMES)
    a = p.parse_args()
    try:
        d = evidence(full=a.reject is None)
        if a.reject:
            return reject(a.reject, d)
        print(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
        return 0
    except RuntimeError as e:
        print(f"UNVERIFIED: {e}", file=sys.stderr)
        return 70


if __name__ == "__main__":
    sys.exit(main())
