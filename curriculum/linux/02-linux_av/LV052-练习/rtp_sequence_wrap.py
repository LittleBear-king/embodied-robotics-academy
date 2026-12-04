#!/usr/bin/env python3
"""Offline RTP sequence-number arithmetic model; no packets, sockets or real media."""
import argparse
import json
import sys

MOD = 65536
HALF = MOD // 2
REORDER = 4
FORWARD = 8
A, B = "G0", "G1"
BINDS = {1: (A, 65532), 21: (B, 0)}
# Positive identity witness is a separate synthetic observer record; the receiver never sees it.
RX = (
    (2, A, 65532, 65532), (4, A, 65533, 65533), (6, A, 65535, 65535),
    (7, A, 0, 65536), (8, A, 65535, 65535), (9, A, 2, 65538),
    (10, A, 1, 65537), (11, A, 3, 65539), (12, A, 5, 65541),
    (13, A, 32773, None), (14, A, 4000, None), (15, A, 65533, None),
    (16, "G-unrelated", 4, None), (18, A, 4, 65540), (19, A, 65534, 65534),
    (22, B, 0, 0), (23, B, 1, 1), (24, A, 0, 65536), (25, B, 3, 3), (26, B, 2, 2),
)
# Egress receipts are independent of receiver count; tick numbers are virtual.
TX = tuple((A, 65532 + j, j, j + 6) for j in range(10)) + tuple(
    (B, j, 21 + j, 27 + j) for j in range(4))


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def lift(anchor, raw):
    d = (raw - anchor % MOD) % MOD
    if d == HALF:
        return None
    return anchor + (d if d < HALF else d - MOD)


class Tracker:
    def __init__(self, generation, base):
        self.generation = generation
        self.base = base
        self.high = None
        self.active = set()
        self.adopted = {}

    def accept(self, g, raw, now):
        # The caller supplies a trusted generation to this educational tracker.
        # It is not inferred from the on-wire sequence field.
        if g != self.generation:
            return "OTHER_GENERATION", None
        need(type(raw) is int and 0 <= raw < MOD, "outside_16_bit_domain")
        if self.high is None:
            if raw != self.base % MOD:
                return "UNCONFIRMED_FIRST", None
            self.high = self.base
            self.active.add(self.base)
            self.adopted[self.base] = now
            return "FIRST", self.base
        n = lift(self.high, raw)
        if n is None:
            return "AMBIGUOUS_HALF", None
        if n < self.base:
            return "BEFORE_BINDING", n
        d = n - self.high
        if d > FORWARD:
            return "OUTSIDE_FORWARD", n
        if d < -REORDER:
            return "OUTSIDE_REORDER", n
        if n in self.active:
            return "DUPLICATE", n
        state = "ADVANCE" if d > 0 else "REORDERED"
        self.high = max(n, self.high)
        self.active.add(n)
        self.active = {v for v in self.active if v >= self.high - REORDER}
        need(n not in self.adopted, "would_credit_same_logical_identity")
        self.adopted[n] = now
        return state, n

    def gaps(self):
        # Audit view, not the bounded active receiver window.
        if self.high is None:
            return []
        return [i for i in range(self.base, self.high + 1) if i not in self.adopted]

    def cycles(self):
        return None if self.high is None else self.high // MOD - self.base // MOD


def hidden(t, gaps):
    return any(a <= t < b for a, b in gaps)


def absence(egress_tick, h, gaps):
    if egress_tick is None:
        return "NO_TX_WITNESS"
    if any(a <= h and b > egress_tick for a, b in gaps):
        return "INGRESS_COVERAGE_INCOMPLETE"
    return "NOT_SEEN_BY_CUT"


def simulate(h, gaps=()):
    active = None
    trackers = {}
    rx_timeline, witnessed, ledger = [], {}, []
    sent = [(g, n, t, deadline) for g, n, t, deadline in TX if t <= h]
    for t in range(h + 1):
        if t in BINDS:
            g, base = BINDS[t]
            need(g not in trackers, "duplicate_trusted_binding")
            old = active.generation if active else None
            active = trackers[g] = Tracker(g, base)
            rx_timeline.append({"tick": t, "state": "TRUSTED_BIND", "generation": g,
                                "previous_generation": old, "bind_base": base})
        for at, g, raw, independently_witnessed in RX:
            if at != t:
                continue
            need(active is not None, "receive_before_binding")
            old_high = active.high
            result, n = active.accept(g, raw, t)
            if old_high is not None:
                need(active.high >= old_high, "anchor_regressed_within_generation")
            if result in ("FIRST", "ADVANCE", "REORDERED"):
                need(any(sg == g and sn == n and et <= t for sg, sn, et, _ in sent),
                     "adopted_outside_synthetic_sender_plan")
                need(n == independently_witnessed, "lift_differs_from_guarded_teacher_truth")
            ev = {"tick": t, "generation": g, "active_generation": active.generation, "raw": raw,
                  "state": result, "high_before": old_high, "high_after": active.high,
                  "cycles_after": active.cycles(), "expanded": n}
            rx_timeline.append(ev)
            if independently_witnessed is not None:
                need(independently_witnessed % MOD == raw, "witness_identity_incongruent")
                if not hidden(t, gaps):
                    witnessed.setdefault((g, independently_witnessed), []).append(ev)
    for g, n, out, deadline in sent:
        t = trackers.get(g)
        adopted = t.adopted.get(n) if t else None
        obs = witnessed.get((g, n), [])
        if adopted is not None:
            status = "ON_TIME" if adopted <= deadline else "LATE"
        elif obs:
            status = "INGRESS_SEEN_TRACKER_REJECT"
        else:
            status = absence(out, h, gaps)
        ledger.append({"generation": g, "extended_sent": n, "raw_sent": n % MOD,
                       "egress_tick": out, "deadline_tick": deadline, "tracker_adopt_tick": adopted,
                       "ingress_witness_ticks": [r["tick"] for r in obs],
                       "ingress_tracker_states": [r["state"] for r in obs], "status": status,
                       "deadline_met": True if status == "ON_TIME" else False if h >= deadline else None})
    stats = {}
    for g, tracker in trackers.items():
        rows = [r for r in ledger if r["generation"] == g]
        on = sum(r["status"] == "ON_TIME" for r in rows)
        late = sum(r["status"] == "LATE" for r in rows)
        need(on + late == len(tracker.adopted), "logical_adoption_partition")
        stats[g] = {"emitted": len(rows), "unique": len(tracker.adopted), "on_time": on, "late": late,
                    "ingress_matched": sum(bool(r["ingress_witness_ticks"]) for r in rows)}
    return {"horizon_inclusive": h, "ingress_gaps_half_open": [list(r) for r in gaps],
            "timeline": rx_timeline, "ledger": ledger, "stats": stats,
            "tracker_gaps": {g: t.gaps() for g, t in trackers.items()}}


def boundary():
    b = {}
    for title, distance in (("past_4", -4), ("past_5", -5), ("future_8", 8), ("future_9", 9),
                            ("half", HALF)):
        t = Tracker(A, 65528)
        need(t.accept(A, 65528, 0)[0] == "FIRST" and t.accept(A, 0, 1)[0] == "ADVANCE",
             "boundary_setup")
        b[title] = t.accept(A, (65536 + distance) % MOD, 2)[0]
    t = Tracker(B, 0)
    t.accept(B, 0, 0)
    b["before_binding"] = t.accept(B, 65535, 1)[0]
    return b


def finite_oracle():
    matched = 0
    for anchor in (65535, 65536, 131080):
        k = anchor // MOD
        for raw in range(MOD):
            candidates = [(k - 1) * MOD + raw, k * MOD + raw, (k + 1) * MOD + raw]
            best = min(abs(a - anchor) for a in candidates)
            tied = [v for v in candidates if abs(v - anchor) == best]
            need(lift(anchor, raw) == (tied[0] if len(tied) == 1 else None),
                 "independent_nearest_representative_oracle")
            matched += 1
    return matched


def evidence(full=True):
    return {"at_9": simulate(9), "at_16": simulate(16), "at_20": simulate(20), "at_26": simulate(26),
            "masked_16": simulate(16, ((7, 8),)), "boundary": boundary(),
            "independent_lift_cases": finite_oracle() if full else None,
            "unwitnessed_emission": absence(None, 16, ())}


NAMES = ("raw-order", "wrap-extra-loss", "old-cycle-plus-wrap", "duplicate-credit",
         "half-pick", "big-reset", "last-received-anchor", "ingress-missing-forever",
         "late-not-received", "old-generation-count", "edge-off-by-one", "no-sender-denominator")


def at(view, t):
    return next(r for r in view["timeline"] if r["tick"] == t)


def row(view, g, n):
    return next(r for r in view["ledger"] if r["generation"] == g and r["extended_sent"] == n)


def reject(key, d):
    s, t, u, mask = (d[i] for i in ("at_16", "at_20", "at_26", "masked_16"))
    first, wrap, dup, reordered = (at(s, i) for i in (6, 7, 8, 10))
    half = at(s, 13)
    b = d["boundary"]
    rules = (
        (241, "RAW_NUMERIC_ORDER_FAILS", wrap["raw"] < first["raw"]
         and wrap["expanded"] > first["expanded"]),
        (242, "CONTIGUOUS_ACROSS_WRAP", wrap["expanded"] - first["expanded"] == 1),
        (243, "OLD_PACKET_MUST_NOT_ADD_CYCLE", dup["expanded"] < wrap["expanded"]
         and dup["cycles_after"] == wrap["cycles_after"] == 1),
        (244, "EXTENDED_ID_DEDUP", dup["state"] == "DUPLICATE"
         and len(row(s, A, 65535)["ingress_witness_ticks"]) == 2 and s["stats"][A]["unique"] == 8),
        (245, "HALF_RANGE_HAS_TWO_CANDIDATES", half["state"] == "AMBIGUOUS_HALF"
         and half["expanded"] is None),
        (246, "UNCONFIRMED_JUMP_CANNOT_REBIND", at(s, 14)["high_before"] == at(s, 14)["high_after"]
         and at(s, 14)["state"] == "OUTSIDE_FORWARD"),
        (247, "ANCHOR_NEVER_REWINDS", reordered["expanded"] < reordered["high_before"] ==
         reordered["high_after"]),
        (248, "WINDOW_AND_COVERAGE_REQUIRED", row(s, A, 65540)["status"] == "NOT_SEEN_BY_CUT"
         and row(t, A, 65540)["status"] == "LATE"
         and row(mask, A, 65534)["status"] == "INGRESS_COVERAGE_INCOMPLETE"),
        (249, "INGRESS_SEEN_BUT_REJECTED", row(t, A, 65534)["status"] == "INGRESS_SEEN_TRACKER_REJECT"
         and row(t, A, 65534)["ingress_witness_ticks"] == [19] and 65534 in t["tracker_gaps"][A]),
        (250, "EPOCH_IN_IDENTITY", at(u, 24)["state"] == "OTHER_GENERATION"
         and at(u, 24)["raw"] == at(u, 22)["raw"] == 0),
        (251, "WINDOW_BOUNDARIES_EXPLICIT", (b["past_4"], b["past_5"], b["future_8"], b["future_9"]) ==
         ("REORDERED", "OUTSIDE_REORDER", "ADVANCE", "OUTSIDE_FORWARD")),
        (252, "ONLY_KNOWN_EMISSIONS_SUPPORT_LOSS_CLAIM", d["unwitnessed_emission"] == "NO_TX_WITNESS"),
    )
    c, reason, seen = rules[NAMES.index(key)]
    need(seen, f"{key}: no witness")
    print(f"{key}: {reason}")
    return c


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--evidence", action="store_true")
    mode.add_argument("--reject", choices=NAMES)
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
