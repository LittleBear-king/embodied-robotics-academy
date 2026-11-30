#!/usr/bin/env python3
"""Synthetic, single-request fixture only. No devices, IO or network."""
def verdict(events):
    if not events or events[0][0] != "request":
        return "insufficient"
    _, ref, start, clk = events[0]
    if any(x[1] != ref or x[3] != clk for x in events):
        return "mismatched_context"
    times = [x[2] for x in events]
    if times != sorted(times):
        return "invalid_order"
    kinds = [x[0] for x in events]
    if kinds == ["request", "reject"]:
        return "rejected"
    if kinds != ["request", "allowed", "sent", "feedback"]:
        return "insufficient"
    return "late" if times[-1] - start > 20 else "confirmed"

def row(*pairs):
    return [(kind, 42, t, "sim_mono") for kind, t in pairs]

cases = [
    ([], "insufficient"),
    (row(("request", 0), ("reject", 2)), "rejected"),
    (row(("request", 0), ("allowed", 1), ("sent", 4)), "insufficient"),
    (row(("request", 0), ("allowed", 1), ("sent", 4), ("feedback", 20)), "confirmed"),
    (row(("request", 0), ("allowed", 1), ("sent", 4), ("feedback", 21)), "late"),
    (row(("request", 0), ("allowed", 2), ("sent", 1), ("feedback", 4)), "invalid_order"),
    (row(("request", 0)) + [("feedback", 7, 2, "sim_mono")], "mismatched_context"),
    (row(("request", 0)) + [("feedback", 42, 2, "other_clock")], "mismatched_context")
]
if __name__ == "__main__":
    for i, (events, expect) in enumerate(cases, 1):
        got = verdict(events)
        if got != expect:
            raise AssertionError((i, got, expect))
        print(f"PASS {i}: {got}")
