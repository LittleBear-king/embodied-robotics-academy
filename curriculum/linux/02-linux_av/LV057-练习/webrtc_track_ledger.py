#!/usr/bin/env python3
"""Offline WebRTC media-track evidence. No actual WebRTC implementation."""
import argparse
from itertools import combinations_with_replacement, product
import json
import sys
from typing import NamedTuple

DIRECTIONS = {"sendrecv": (True, True), "sendonly": (True, False),
              "recvonly": (False, True), "inactive": (False, False)}
NEGOTIATED = {"a": ("sendrecv", "recvonly"), "v": ("sendonly", "recvonly"),
              "q": ("sendrecv", "inactive")}
CONTROL = {"agreement": 5, "remote_track": 6, "ice": 9, "media_secure": 10}
PEERS = {"p1": (0, 50), "p2": (48, 70)}
# This application has separately verified route readiness for the new peer at 50.
# Source epochs are fixture labels, not an extra field in WebRTC or RTP.
SOURCE = {("p1", "a", 1): (10, 50), ("p1", "v", 1): (10, 30),
          ("p1", "v", 2): (30, 50), ("p2", "v", 1): (50, 70)}
RECEIVER = {("p1", "v", 1): "rv", ("p1", "v", 2): "rv", ("p2", "v", 1): "rv-new"}


class Stop(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Stop(reason)


def route(offer, answer):
    out, inc = DIRECTIONS[offer]
    remote_out, remote_inc = DIRECTIONS[answer]
    require(not (remote_out and not inc or remote_inc and not out),
            "invalid_answer_direction")
    return out and remote_inc, inc and remote_out


class Unit(NamedTuple):
    peer: str
    mid: str
    epoch: int
    name: str
    plan: int
    due: int
    submitted: object
    egress: object
    ingress: object
    decoded: object
    presented: object
    coverage: bool = True


UNITS = (
    Unit("p1", "a", 1, "a0", 11, 17, 11, 12, 14, 15, 16),
    Unit("p1", "v", 1, "v0", 13, 20, 13, 14, 16, 18, 19),
    Unit("p1", "v", 1, "v1", 14, 24, 14, 15, 18, 22, 26),
    Unit("p1", "v", 1, "v2", 15, 23, None, None, None, None, None),
    Unit("p1", "v", 1, "v3", 17, 25, 17, None, None, None, None),
    Unit("p1", "v", 1, "v4", 18, 26, 18, 19, None, None, None),
    Unit("p1", "v", 1, "v5", 19, 27, 19, 20, None, None, None, False),
    Unit("p1", "v", 1, "v6", 20, 28, 20, 21, 24, None, None),
    Unit("p1", "v", 1, "v7", 27, 35, 27, 28, 31, None, None),
    Unit("p1", "v", 2, "v0", 30, 35, 30, 31, 33, 34, 35),
    Unit("p1", "v", 2, "v9", 43, 49, 43, 44, 47, 48, None),
    Unit("p1", "v", 2, "v10", 47, 54, 47, 48, 52, None, None),
    Unit("p2", "v", 1, "v0", 51, 55, 51, 52, 53, 54, 55),
    Unit("p1", "q", 1, "q0", 15, 20, None, None, None, None, None),
)


def seen(value, cap):
    return value is not None and value <= cap


def active(t, window):
    return window[0] <= t < window[1]


def exhausted_stage(p, cap, peer_window, source_window):
    if not seen(p.submitted, cap):
        return "no_application_submission"
    if not seen(p.egress, cap):
        return "no_egress_witness"
    if not seen(p.ingress, cap):
        return "not_seen_at_ingress" if p.coverage else "ingress_coverage_unknown"
    if not active(p.ingress, peer_window):
        return "retired_peer_epoch"
    if not active(p.ingress, source_window):
        return "retired_source_epoch"
    if not seen(p.decoded, p.due):
        return "not_decoded_by_due"
    if not seen(p.presented, cap):
        return "no_presentation_by_due"
    return "timely" if p.presented <= p.due else "presentation_after_due"


def direction_eligible(p):
    return route(*NEGOTIATED[p.mid])[0]


def verdict(p, cap, eligible, peer_window=None, source_window=None):
    if not eligible:
        return "direction_excluded"
    if cap < p.due:
        return "pending"
    return exhausted_stage(p, cap, peer_window, source_window)


def status(p, cap):
    return verdict(p, cap, direction_eligible(p), PEERS[p.peer],
                   SOURCE.get((p.peer, p.mid, p.epoch)))


def unit_key(p):
    return p.peer, p.mid, p.epoch, p.name


class Sample(NamedTuple):
    peer: str
    report: str
    direction: str
    kind: str
    mid: str
    when: int
    counters: dict


A0 = Sample("p1", "audio-in", "inbound-rtp", "audio", "a", 26, {"packets": 36})
A1 = A0._replace(when=29, counters={"packets": 48})
V0 = Sample("p1", "vin", "inbound-rtp", "video", "v", 26, {"packets": 100, "decoded": 12})
V1 = V0._replace(when=29)
V2 = V1._replace(peer="p2", when=55, counters={"packets": 115, "decoded": 15})


def delta(old, new, field):
    require(old[:5] == new[:5], "same_stats_identity_required")
    require(old.when < new.when, "ordered_samples_required")
    require(field in old.counters and field in new.counters, "counter_not_observed")
    require(old.counters[field] <= new.counters[field], "counter_discontinuity")
    return new.counters[field] - old.counters[field]


HARDWARE = {"smi": True, "encoder_advertised": True,
            "capabilities": ("compute", "utility"), "runtime_lib_missing": True,
            "init_failed_missing_lib": True}
UNRESOLVED = {"local_encoded": True, "signaled": True, "decoded_delta": 0}


def triage(x):
    if (x.get("runtime_lib_missing") and x.get("init_failed_missing_lib")
            and "video" not in x["capabilities"]):
        return "runtime_encoder_library_exposure"
    if x.get("local_encoded") and x.get("signaled") and x.get("decoded_delta") == 0:
        return "supply_transport_decode_unresolved"
    return "unknown"


def direction_grid():
    valid = [
        [ (True, True), (False, True), (True, False), (False, False)],
        [None, None, (True, False), (False, False)],
        [None, (False, True), None, (False, False)],
        [None, None, None, (False, False)],
    ]
    count = 0
    for i, left in enumerate(DIRECTIONS):
        for j, right in enumerate(DIRECTIONS):
            try:
                got = route(left, right)
            except Stop as e:
                require(str(e) == "invalid_answer_direction", "direction_oracle")
                got = None
            require(got == valid[i][j], "direction_oracle")
            count += 1
    return count


def independent_grid():
    states = {
        0: "no_application_submission",
        1: "no_egress_witness",
        3: "not_decoded_by_due",
    }
    count = 0
    ticks = range(9, 13)
    for length in range(6):
        for milestones in combinations_with_replacement(ticks, length):
            expanded = milestones + (None,) * (5 - length)
            for cap, due, covered in product(ticks, ticks, (False, True)):
                p = Unit("test", "v", 1, "n", 9, due, *expanded, covered)
                by_cap = sum(t in range(cap + 1) for t in milestones)
                by_due = sum(t in range(due + 1) for t in milestones)
                if cap < due:
                    want = "pending"
                else:
                    if by_cap in states:
                        want = states[by_cap]
                    elif by_cap == 2:
                        want = ("not_seen_at_ingress" if covered
                                else "ingress_coverage_unknown")
                    elif by_due < 4:
                        want = "not_decoded_by_due"
                    elif by_cap == 4:
                        want = "no_presentation_by_due"
                    else:
                        want = "timely" if by_due == 5 else "presentation_after_due"
                require(verdict(p, cap, True, (0, 20), (0, 20)) == want,
                        "finite_milestone_oracle")
                count += 1
    return count


def validate_fixture():
    require(len({unit_key(p) for p in UNITS}) == len(UNITS), "duplicate_unit_key")
    for p in UNITS:
        times = (p.submitted, p.egress, p.ingress, p.decoded, p.presented)
        observations = [x for x in times if x is not None]
        require(observations == sorted(observations)
                and times[:len(observations)] == tuple(observations)
                and p.plan <= p.due
                and all(p.plan <= x for x in observations), "fixture_time_chain")
        if p.egress is not None:
            require(direction_eligible(p) and active(p.egress, SOURCE[unit_key(p)[:3]]),
                    "fixture_unapproved_egress")


def evidence():
    validate_fixture()
    cohort = [p for p in UNITS if direction_eligible(p) and p.due <= 56]
    good_ingress = [p for p in cohort if p.ingress is not None
                    and active(p.ingress, PEERS[p.peer])
                    and active(p.ingress, SOURCE[p.peer, p.mid, p.epoch])]
    return {
        "control": [[t, *(when <= t for when in CONTROL.values())] for t in (6, 9, 10)],
        "cohort_56": {":".join(map(str, unit_key(p))): status(p, 56) for p in UNITS},
        "same_receiver": list(RECEIVER.values()),
        "settle": [len(cohort), sum(seen(p.submitted, 56) for p in cohort),
                   sum(seen(p.egress, 56) for p in cohort),
                   sum(seen(p.ingress, 56) for p in cohort), len(good_ingress),
                   sum(seen(p.decoded, 56) for p in good_ingress),
                   sum(status(p, 56) == "timely" for p in cohort)],
        "stats": {"audio_packets": delta(A0, A1, "packets"),
                  "video_packets": delta(V0, V1, "packets"),
                  "video_decoded": delta(V0, V1, "decoded")},
        "cases": [triage(HARDWARE), triage(UNRESOLVED)],
        "direction_cases": direction_grid(), "grid": independent_grid(),
    }


def rejection(name):
    if name == "stable_implies_flow":
        require(CONTROL["media_secure"] <= CONTROL["agreement"],
                "secure_media_evidence_required")
    elif name == "direction_is_local_preference":
        offer, _ = NEGOTIATED["q"]
        require(DIRECTIONS[offer][0] == direction_eligible(UNITS[-1]),
                "negotiated_path_required")
    elif name == "bundle_is_video":
        require(delta(A0, A1, "packets") + delta(V0, V1, "packets")
                == delta(V0, V1, "packets"), "select_media_report")
    elif name == "stats_cross_peer":
        delta(V1, V2, "decoded")
    elif name == "absent_is_zero":
        delta(A0, A1, "decoded")
    elif name == "reused_receiver_is_source":
        a, b = UNITS[1], UNITS[9]
        require(RECEIVER[unit_key(a)[:3]] != RECEIVER[unit_key(b)[:3]]
                or unit_key(a) == unit_key(b), "source_epoch_required")
    elif name == "reused_mid_is_peer":
        a, b = UNITS[1], UNITS[12]
        require(unit_key(a)[1:] != unit_key(b)[1:] or unit_key(a) == unit_key(b),
                "peer_epoch_required")
    elif name == "ingress_means_decoded":
        p = UNITS[7]
        require(not seen(p.ingress, p.due) or seen(p.decoded, p.due), "decode_not_proven")
    elif name == "decode_means_shown":
        p = UNITS[10]
        require(not seen(p.decoded, p.due) or seen(p.presented, p.due),
                "presentation_not_proven")
    elif name == "gap_is_network_loss":
        require(status(UNITS[5], 56) == status(UNITS[6], 56),
                "ingress_observation_incomplete")
    elif name == "app_absence_is_loss":
        require(status(UNITS[3], 56) == "not_seen_at_ingress", "no_application_submission")
    elif name == "gpu_visible_means_encode":
        require(not HARDWARE["smi"] or triage(HARDWARE) != "runtime_encoder_library_exposure",
                "runtime_encoder_not_proven")
    elif name == "black_means_network":
        require(triage(UNRESOLVED) == "network_confirmed", "missing_stage_evidence")
    elif name == "count_future_as_miss":
        require(status(UNITS[7], 25) != "pending", "due_time_required")


CASES = {
    "stable_implies_flow": (241, "secure_media_evidence_required"),
    "direction_is_local_preference": (242, "negotiated_path_required"),
    "bundle_is_video": (243, "select_media_report"),
    "stats_cross_peer": (244, "same_stats_identity_required"),
    "absent_is_zero": (245, "counter_not_observed"),
    "reused_receiver_is_source": (246, "source_epoch_required"),
    "reused_mid_is_peer": (247, "peer_epoch_required"),
    "ingress_means_decoded": (248, "decode_not_proven"),
    "decode_means_shown": (249, "presentation_not_proven"),
    "gap_is_network_loss": (250, "ingress_observation_incomplete"),
    "app_absence_is_loss": (251, "no_application_submission"),
    "gpu_visible_means_encode": (252, "runtime_encoder_not_proven"),
    "black_means_network": (253, "missing_stage_evidence"),
    "count_future_as_miss": (254, "due_time_required"),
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
        except Stop as error:
            print(f"UNVERIFIED: {error}", file=sys.stderr)
            return 70
    status_code, reason = CASES[args.reject]
    try:
        rejection(args.reject)
    except Stop as error:
        if str(error) == reason:
            print(f"{args.reject}: {reason}", file=sys.stderr)
            return status_code
        print(f"UNVERIFIED: {error}", file=sys.stderr)
        return 70
    print(f"UNVERIFIED: {args.reject} was not rejected", file=sys.stderr)
    return 70


if __name__ == "__main__":
    sys.exit(main())
