#!/usr/bin/env python3
"""Synthetic silence and outage evidence; no audio, video, clocks or network."""
import argparse
from dataclasses import dataclass, replace
from itertools import product
from fractions import Fraction as F
import json
import sys
from typing import Optional


class Reject(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Reject(reason)


@dataclass(frozen=True)
class Permit:
    epoch: int
    start: int
    stop: int


@dataclass(frozen=True)
class Slot:
    label: str
    start: int
    due: int
    epoch: int
    mode: str = "active"
    permit: Optional[Permit] = None
    nonproduction: bool = False
    tx: Optional[int] = None
    rx: Optional[int] = None
    rx_epoch: Optional[int] = None
    ready: Optional[int] = None
    level: str = "content"
    render: str = "conceal_zero"
    covered: bool = True
    heartbeat: Optional[int] = None


def slot(i, **kwargs):
    return Slot(f"S{i:02}", i * 10, i * 10 + 10, 1 if i < 10 else 2 if i < 14 else 3, **kwargs)


SLOTS = (
    slot(0, tx=1, rx=4, rx_epoch=1, ready=7, level="zero", render="source_zero"),
    slot(1, tx=11, rx=14, rx_epoch=1, ready=17, level="quiet", render="source_quiet"),
    slot(2, mode="dtx", permit=Permit(1, 20, 31), render="comfort"),
    slot(3, mode="pause", permit=Permit(1, 30, 41), render="no_output"),
    slot(4, tx=41),
    slot(5, nonproduction=True, heartbeat=59),
    slot(6),
    slot(7, tx=71, covered=False),
    slot(8, tx=81, rx=84, rx_epoch=1),
    slot(9, tx=91, rx=101, rx_epoch=1, ready=103),
    slot(10, tx=101, rx=104, rx_epoch=1),
    slot(11, tx=111, rx=114, rx_epoch=2, ready=118, render="source_content"),
    slot(12, tx=121, rx=124, rx_epoch=2, ready=127, render="source_content"),
    slot(13, mode="eos", permit=Permit(2, 130, 160), render="no_output"),
    slot(14, mode="dtx", permit=Permit(3, 140, 150), render="comfort"),
)
H = 160
MODE_NAMES = {"dtx": "declared_dtx", "pause": "planned_pause", "eos": "normal_eos"}


def seen(t, cap):
    return t is not None and t <= cap


def permit_covers(window):
    p = window.permit
    return (p is not None and p.epoch == window.epoch
            and p.start <= window.start and window.due < p.stop)


def result(w, horizon):
    if horizon < w.due:
        return "pending"
    if w.mode != "active":
        if seen(w.tx, horizon):
            return "suppression_conflict"
        if permit_covers(w):
            return MODE_NAMES[w.mode]
        return "suppression_unconfirmed"
    if w.nonproduction:
        return "source_unready"
    if not seen(w.tx, horizon):
        return "egress_unknown"
    if not seen(w.rx, horizon):
        return "ingress_missing" if w.covered else "ingress_unknown"
    if w.rx_epoch != w.epoch:
        return "stale_epoch"
    if w.rx > w.due:
        return "late"
    if not seen(w.ready, horizon):
        return "after_ingress_not_ready"
    if w.ready > w.due:
        return "late"
    return "source_" + w.level


def av_error(audio, video, origin):
    if audio is None or video is None or origin != "independent_source_marker":
        return None
    return [audio[0] - video[1], audio[1] - video[0]]


def age(at, last):
    return at - last if last is not None else None


def check_grid():
    count = 0
    for scenario, due, cover, level, h in product(range(8), (6, 8, 10),
                                                   (False, True),
                                                   ("zero", "quiet", "content"), range(12)):
        tx = due - 4 if scenario >= 2 else None
        when = due - 2 if scenario >= 3 else None
        if scenario == 6:
            when = due + 1
        ready = {5: due - 1, 6: due + 2, 7: due + 1}.get(scenario)
        epoch = 1 if scenario == 3 else 2 if when is not None else None
        w = Slot("grid", 0, due, 2, nonproduction=scenario == 0, tx=tx, rx=when,
                 rx_epoch=epoch, ready=ready, covered=cover, level=level)

        # Independent scenario table; the two right-open future segments are
        # selected by comparison to elapsed offsets, not by inspecting fields.
        absent = "ingress_missing" if cover else "ingress_unknown"
        by_design = ("source_unready", "egress_unknown", absent, "stale_epoch",
                     "after_ingress_not_ready", "source_" + level,
                     absent if h == due else "late",
                     "after_ingress_not_ready" if h == due else "late")
        want = "pending" if h < due else by_design[scenario]
        require(result(w, h) == want, "finite_cut_oracle")
        count += 1
    return count


def mean_square(values):
    return str(F(sum(v*v for v in values), len(values))) if values else None


def evidence():
    z = [result(row, H) for row in SLOTS]
    active = [v for r, v in zip(SLOTS, z) if r.mode == "active"]
    valid = sum(v in ("source_zero", "source_quiet", "source_content") for v in active)
    require(all(row.tx is None or row.tx >= row.start for row in SLOTS),
            "fixture_transmit_timeline")
    return {
        "settled": z,
        "cohort": [len(SLOTS), len(active), valid,
                   sum(v in MODE_NAMES.values() for v in z),
                   z.count("suppression_unconfirmed"), len(active) - valid],
        "crossings": [result(SLOTS[9], 100), z[9], result(SLOTS[11], 115), z[11]],
        "heartbeat": [seen(SLOTS[5].heartbeat, SLOTS[5].due), z[5]],
        "quiet_contrast": [SLOTS[0].render, SLOTS[4].render, z[0], z[4]],
        "marks": [av_error((101, 102), (100, 101), "independent_source_marker"),
                  av_error(None, (200, 201), "no_audio_marker"),
                  av_error((211, 212), (210, 211), "concealment_timestamp"),
                  av_error((321, 323), (320, 321), "independent_source_marker")],
        "display_age": [age(70, None), age(70, 60), age(120, 60)],
        "energy_arithmetic": [mean_square((0, 0)), mean_square((2, -2)),
                              mean_square(())],
        "permit_contrast": [result(replace(SLOTS[2], tx=21), H),
                            result(replace(SLOTS[2], permit=Permit(2, 20, 31)), H)],
        "grid": check_grid(),
    }


def rejection(name):
    z = [result(row, H) for row in SLOTS]
    if name == "silence_means_lost":
        require(z[0] != "source_zero", "valid_source_sample_required")
    elif name == "zero_fill_means_valid":
        require(SLOTS[4].render != "conceal_zero" or z[4] == "source_zero",
                "concealment_is_not_source")
    elif name == "no_packets_is_dtx":
        bad = replace(SLOTS[2], permit=None)
        require(result(bad, H) == "declared_dtx", "suppression_witness_required")
    elif name == "stale_dtx_authorized":
        require(permit_covers(SLOTS[-1]), "suppression_valid_through_due_required")
    elif name == "heartbeat_means_media":
        r = SLOTS[5]
        require(not seen(r.heartbeat, r.due) or z[5].startswith("source_content"),
                "control_liveness_not_media")
    elif name == "quiet_is_mathematical_zero":
        require(z[1] == z[0], "retain_energy_semantics")
    elif name == "mask_is_loss":
        require(z[7] == z[4], "ingress_coverage_required")
    elif name == "post_ingress_as_network":
        require(z[8] == z[4], "preserve_post_ingress_boundary")
    elif name == "late_backfill":
        require(result(SLOTS[9], SLOTS[9].due) != "ingress_missing" or z[9] != "late",
                "immutable_deadline_result")
    elif name == "stale_epoch_as_media":
        require(z[10] != "stale_epoch", "active_epoch_required")
    elif name == "normal_end_is_failure":
        require(z[13] != "normal_eos", "preserve_intentional_end")
    elif name == "no_sound_means_zero_skew":
        require(av_error(None, (200, 201), "no_audio_marker") == [0, 0],
                "independent_sync_marker_required")
    elif name == "future_gap":
        require(result(SLOTS[11], 115) != "pending", "due_time_required")
    elif name == "comfort_as_original":
        require(SLOTS[2].render != "comfort" or z[2] == "source_content",
                "known_local_audio_origin_required")


CASES = {
    "silence_means_lost": (241, "valid_source_sample_required"),
    "zero_fill_means_valid": (242, "concealment_is_not_source"),
    "no_packets_is_dtx": (243, "suppression_witness_required"),
    "stale_dtx_authorized": (244, "suppression_valid_through_due_required"),
    "heartbeat_means_media": (245, "control_liveness_not_media"),
    "quiet_is_mathematical_zero": (246, "retain_energy_semantics"),
    "mask_is_loss": (247, "ingress_coverage_required"),
    "post_ingress_as_network": (248, "preserve_post_ingress_boundary"),
    "late_backfill": (249, "immutable_deadline_result"),
    "stale_epoch_as_media": (250, "active_epoch_required"),
    "normal_end_is_failure": (251, "preserve_intentional_end"),
    "no_sound_means_zero_skew": (252, "independent_sync_marker_required"),
    "future_gap": (253, "due_time_required"),
    "comfort_as_original": (254, "known_local_audio_origin_required"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--evidence", action="store_true")
    modes.add_argument("--reject", choices=CASES)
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
        rejection(args.reject)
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
