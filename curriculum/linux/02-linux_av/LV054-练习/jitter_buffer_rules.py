#!/usr/bin/env python3
"""Finite, deterministic jitter-buffer model; no sockets, packets, devices or real media."""
import argparse
from collections import Counter, namedtuple
from itertools import product
import json
import sys

G, OLD = "G-now", "G-old"
Unit = namedtuple("Unit", "media parts")
Arrival = namedtuple("Arrival", "tick generation unit part")
PLAN = tuple(Unit(10 * i, 0 if i == 8 else 2 if i == 3 else 1) for i in range(10))
ARRIVALS = tuple(Arrival(*a) for a in (
    (6, G, 0, 0), (25, G, 1, 0), (36, G, 3, 0), (38, G, 2, 0),
    (41, OLD, 4, 0), (42, G, 4, 0), (44, G, 4, 0), (53, G, 5, 0),
    (62, G, 6, 0), (72, G, 7, 0),
))


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


def overlaps(egress, h, gaps):
    return any(a <= h and z > egress for a, z in gaps)


def visible(t, h, gaps):
    return t <= h and not any(a <= t < z for a, z in gaps)


def run(plan, arrivals, delay, capacity, cutoff, gaps=(), egress_offset=1):
    due = [u.media + delay for u in plan]
    queue = set()
    finished = {}
    egress = {(i, j): u.media + egress_offset + j for i, u in enumerate(plan)
              for j in range(u.parts)}
    local_events = []
    rx = {}
    discards = {}
    s = Counter()
    actions = [(a.tick, 0, k, a) for k, a in enumerate(arrivals)]
    actions += [(tick, 1, i, None) for i, tick in enumerate(due)]
    # First expose outgoing evidence separately; receiver events in this lab start after egress.
    send_trace = [{"tick": t, "unit": i, "part": j, "generation": G}
                  for (i, j), t in sorted(egress.items(), key=lambda row: row[1]) if t <= cutoff]
    for tick, phase, i, a in sorted(actions):
        if tick > cutoff:
            break
        before = len(queue)
        if phase == 0:
            key = (a.unit, a.part)
            if a.generation != G:
                label = "STALE_GENERATION"
                s["stale_generation"] += 1
            else:
                need(key in egress and egress[key] <= tick, "not_in_own_sender_fixture")
                if visible(tick, cutoff, gaps):
                    rx.setdefault(key, []).append(tick)
                if a.unit in finished:
                    label = "AFTER_DEADLINE"
                    s["late_discards"] += 1
                elif key in queue:
                    label = "DUPLICATE"
                    s["duplicates"] += 1
                elif before >= capacity:
                    label = "CAPACITY_DISCARD"
                    s["capacity_discards"] += 1
                else:
                    label = "ADMIT"
                    queue.add(key)
                    s["admitted"] += 1
                    s["high_water"] = max(s["high_water"], len(queue))
                if label in ("AFTER_DEADLINE", "CAPACITY_DISCARD"):
                    discards.setdefault(key, []).append(label)
            local_events.append({"tick": tick, "event": label, "generation": a.generation,
                                 "unit": a.unit, "part": a.part, "before": before, "after": len(queue)})
            continue
        expectation = set(range(plan[i].parts))
        held = {j for u, j in queue if u == i}
        require_all = held == expectation
        for j in held:
            queue.remove((i, j))
        if not expectation:
            output = "PLANNED_SILENCE"
            s["planned_silence"] += 1
        elif require_all:
            output = "REAL"
            s["real"] += 1
            s["real_output_parts"] += len(held)
        else:
            output = "SUBSTITUTE"
            s["substitute"] += 1
            s["partial_discard_parts"] += len(held)
        finished[i] = {"output": output, "output_tick": tick,
                       "released_parts": sorted(held), "unusable_parts": sorted(expectation - held)}
        local_events.append({"tick": tick, "event": output, "unit": i, "released_parts": sorted(held),
                             "before": before, "after": len(queue)})
    units = {}
    for i, u in enumerate(plan):
        result = finished.get(i, {"output": "NOT_DUE", "output_tick": None,
                                  "released_parts": [], "unusable_parts": []})
        why = {}
        for j in result["unusable_parts"]:
            key = (i, j)
            dropped = discards.get(key, [])
            if "CAPACITY_DISCARD" in dropped:
                label = "LOCAL_CAPACITY"
            elif "AFTER_DEADLINE" in dropped:
                label = "LATE_INGRESS"
            elif egress[key] > cutoff:
                label = "NO_EGRESS_WITNESS"
            elif overlaps(egress[key], cutoff, gaps):
                label = "INGRESS_COVERAGE_INCOMPLETE"
            else:
                label = "EGRESS_INGRESS_GAP_BY_CUT"
            why[str(j)] = label
        reasons = set(why.values())
        boundary = (next(iter(reasons)) if len(reasons) == 1 else "MULTIPLE_PART_BOUNDARIES"
                    if reasons else {"REAL": "READY_BY_DEADLINE", "NOT_DUE": "DEADLINE_OPEN",
                                     "PLANNED_SILENCE": "NO_EGRESS_PLANNED"}[result["output"]])
        units[str(i)] = dict(result, planned_deadline=due[i], media_tick=u.media,
                             boundary=boundary, part_boundaries=why,
                             ingress={str(j): rx.get((i, j), []) for j in range(u.parts)})
    stats = {k: s[k] for k in ("real", "substitute", "planned_silence", "high_water",
                               "admitted", "capacity_discards", "late_discards", "duplicates",
                               "stale_generation", "partial_discard_parts", "real_output_parts")}
    stats.update(not_due=len(plan)-len(finished), ingress_unique=len(rx), egress_visible=len(send_trace))
    need(s["admitted"] == s["real_output_parts"] + s["partial_discard_parts"] + len(queue)
         and 0 <= len(queue) <= capacity and s["high_water"] <= capacity, "resident_conservation")
    need(len(finished) == s["real"] + s["substitute"] + s["planned_silence"], "output_partition")
    return {"delay": delay, "capacity_in_parts": capacity, "cut_inclusive": cutoff,
            "ingress_gaps_half_open": [list(r) for r in gaps], "sender_timeline": send_trace,
            "receiver_decisions": local_events, "units": units, "pending_buffer": [list(x) for x in sorted(queue)],
            "stats": stats}


def independent_policy_profiles():
    """Per-tick boolean ledger, independent of the ordered-event buffer."""
    profiles = 0
    seq = tuple(Unit(2 * i, 1) for i in range(4))
    h = 10
    for c, d in product((1, 2, 3), (2, 4)):
        for offsets in product((None, 0, 1, 2, 5), repeat=4):
            arrivals = tuple(Arrival(u.media + t, G, i, 0)
                             for i, (u, t) in enumerate(zip(seq, offsets)) if t is not None)
            have = [False] * len(seq)
            out = [False] * len(seq)
            max_depth = 0
            cap_drop = late = 0
            for t in range(h + 1):
                for i, (u, a) in enumerate(zip(seq, offsets)):
                    if a is None or u.media + a != t:
                        continue
                    too_late = t > u.media + d
                    room = sum(have) < c
                    late += int(too_late)
                    cap_drop += int(not too_late and not room)
                    have[i] = not too_late and room
                    max_depth = max(max_depth, sum(have))
                for i, u in enumerate(seq):
                    if u.media + d == t:
                        out[i], have[i] = have[i], False
            oracle = [("REAL" if got else "SUBSTITUTE") for got in out]
            r = run(seq, arrivals, d, c, h, egress_offset=0)
            need([v["output"] for v in r["units"].values()] == oracle
                 and (r["stats"]["high_water"], r["stats"]["capacity_discards"], r["stats"]["late_discards"])
                 == (max_depth, cap_drop, late), "finite_policy_reference_mismatch")
            profiles += 1
    return profiles


def evidence(full=True):
    def trace(b, c, h, gaps=()):
        return run(PLAN, ARRIVALS, b, c, h, gaps)
    return {"short": trace(15, 2, 100), "long_tight": trace(25, 2, 100),
            "long_roomy": trace(25, 3, 100), "short_35": trace(15, 2, 35),
            "short_120": trace(15, 2, 120), "masked_100": trace(15, 2, 100, ((35, 40),)),
            "independent_policy_profiles": independent_policy_profiles() if full else None}


NAMES = ("arrival-is-playout", "exact-tick-excluded", "drop-is-loss", "reopen-late-slot",
         "count-partial-as-real", "conceal-is-real", "silence-is-loss", "pending-is-expired",
         "larger-latency-always-better", "unlimited-capacity", "duplicate-reserves-slot",
         "stale-gen-count", "masked-gap-is-physical")


def reject(key, d):
    s, t, r = (d[x] for x in ("short", "long_tight", "long_roomy"))
    a, b, c = (q["units"] for q in (s, t, r))
    events = s["receiver_decisions"]
    same_tick = [e["event"] for e in events if e["tick"] == 25]
    rules = (
        (241, "ARRIVAL_IS_NOT_PLAYOUT", a["0"]["ingress"]["0"] == [6] and a["0"]["output_tick"] == 15),
        (242, "ARRIVAL_PHASE_BEFORE_DEADLINE", same_tick == ["ADMIT", "REAL"]
         and a["1"]["output"] == "REAL"),
        (243, "LOCAL_CAPACITY_NOT_TRANSIT", b["4"]["ingress"]["0"] == [42, 44]
         and b["4"]["boundary"] == "LOCAL_CAPACITY"),
        (244, "DEADLINE_DECISION_FINAL", a["2"]["output"] == "SUBSTITUTE"
         and a["2"]["output_tick"] == d["short_35"]["units"]["2"]["output_tick"]
         and a["2"]["boundary"] == "LATE_INGRESS"),
        (245, "ALL_PARTS_REQUIRED", a["3"]["released_parts"] == [0]
         and a["3"]["unusable_parts"] == [1] and a["3"]["output"] == "SUBSTITUTE"),
        (246, "SUBSTITUTE_NOT_ORIGINAL", s["stats"]["substitute"] == 2 and s["stats"]["real"] == 6),
        (247, "PLANNED_SILENCE_NOT_LOSS", a["8"]["output"] == "PLANNED_SILENCE"
         and not [e for e in s["sender_timeline"] if e["unit"] == 8]),
        (248, "DEADLINE_NOT_YET_DUE", a["9"]["output"] == "NOT_DUE"
         and d["short_120"]["units"]["9"]["output"] == "SUBSTITUTE"),
        (249, "WAITING_BUDGET_AND_CAPACITY_INDEPENDENT", s["stats"]["real"] > t["stats"]["real"]
         and t["stats"]["real"] < r["stats"]["real"] and c["2"]["output"] == "REAL"),
        (250, "RESIDENT_PART_BUDGET_ENFORCED", t["stats"]["capacity_discards"] == 3
         and r["stats"]["capacity_discards"] == 0 and r["stats"]["high_water"] == 3),
        (251, "NO_EXTRA_SLOT_FOR_ADMITTED_DUPLICATE", any(
         z["event"] == "DUPLICATE" and z["before"] == z["after"] for z in events)),
        (252, "GENERATION_CHECK_BEFORE_ADMISSION", any(
         z["event"] == "STALE_GENERATION" and z["before"] == z["after"] for z in events)),
        (253, "OBSERVATION_COVERAGE_REQUIRED", d["masked_100"]["units"]["3"]["boundary"] ==
         "INGRESS_COVERAGE_INCOMPLETE" and a["3"]["boundary"] == "EGRESS_INGRESS_GAP_BY_CUT"),
    )
    status, why, witnessed = rules[NAMES.index(key)]
    need(witnessed, f"{key}: expected failure has no witness")
    print(f"{key}: {why}")
    return status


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
