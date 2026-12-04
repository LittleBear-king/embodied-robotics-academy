"""Typed toy paired replay, with no device, actual material data or physics model."""
import argparse
import csv
from dataclasses import dataclass, replace
from pathlib import Path

TIMES = (0, 10, 20, 30, 40, 50, 60)
COMMAND = (0, 1, 3, 5, 3, 1, 0)
CLOCK = "synthetic-trigger-v1"


@dataclass(frozen=True)
class Series:
    condition: str
    landmark: str
    quantity: str
    unit: str
    reference: str
    clock: str
    times: tuple
    values: tuple


@dataclass(frozen=True)
class Trial:
    condition: str
    command: tuple
    times: tuple
    clock: str
    joint: Series
    skin: Series | None = None


def series(trial, point, quantity, unit, values):
    return Series(trial, point, quantity, unit, "toy_head_v1", CLOCK, TIMES, values)


BARE = Trial("bare", COMMAND, TIMES, CLOCK,
             series("bare", "joint_J", "angle", "toy_deg", (0,1,3,4,3,2,1)))
SKINNED = Trial("skinned", COMMAND, TIMES, CLOCK,
                  series("skinned", "joint_J", "angle", "toy_deg", (0,0,2,3,3,2,1)),
                  series("skinned", "lip_L", "lift", "toy_mm", (0,0,1,2,3,3,1)))


def aligned(trial, sample):
    n = len(trial.times)
    if (n == 0 or len(trial.command) != n or len(sample.values) != n or
            any(a >= b for a,b in zip(trial.times,trial.times[1:]))):
        raise ValueError("bad cadence or sample count")
    if (sample.condition, sample.clock, sample.times) != (trial.condition, trial.clock, trial.times):
        raise ValueError("unaligned condition/clock/time")


def typed_delta(a, b):
    if (a.landmark,a.quantity,a.unit,a.reference,a.clock,a.times) != (
        b.landmark,b.quantity,b.unit,b.reference,b.clock,b.times
    ):
        raise ValueError("incompatible typed measurements")
    if len(a.values) != len(a.times) or len(b.values) != len(b.times):
        raise ValueError("bad sample count")
    return tuple(None if x is None or y is None else y-x for x,y in zip(a.values,b.values))


def compare_trials(bare, skinned):
    if (bare.condition, skinned.condition) != ("bare", "skinned"):
        raise ValueError("wrong conditions")
    if (bare.command,bare.times,bare.clock) != (skinned.command,skinned.times,skinned.clock):
        raise ValueError("not the same input/clock/grid")
    aligned(bare, bare.joint)
    aligned(skinned, skinned.joint)
    return typed_delta(bare.joint, skinned.joint)


def bridge(trial):
    """Explicit invented model: predict lip lift = 2 toy_mm/toy_deg * joint angle."""
    if trial.condition != "skinned" or trial.skin is None:
        raise ValueError("missing installed-skin observation")
    aligned(trial, trial.joint)
    aligned(trial, trial.skin)
    if (trial.joint.landmark, trial.joint.quantity, trial.joint.unit, trial.joint.reference,
        trial.skin.landmark, trial.skin.quantity, trial.skin.unit, trial.skin.reference) != (
            "joint_J","angle","toy_deg","toy_head_v1","lip_L","lift","toy_mm","toy_head_v1"):
        raise ValueError("bridge not approved for these observables")
    predicted = replace(trial.skin, values=tuple(None if x is None else 2*x for x in trial.joint.values))
    return predicted.values, typed_delta(predicted, trial.skin)


def first_at_least(values, threshold):
    return next((t for t,v in zip(TIMES,values) if v is not None and v>=threshold), None)


def audit():
    joint = compare_trials(BARE, SKINNED)
    prediction, residual = bridge(SKINNED)
    assert joint == (0,-1,-1,-1,0,0,0)
    assert prediction == (0,0,4,6,6,4,2)
    assert residual == (0,0,-3,-4,-3,-1,-1)
    assert first_at_least(BARE.joint.values,3) == 20
    assert first_at_least(SKINNED.joint.values,3) == 30
    assert first_at_least(SKINNED.skin.values,3) == 40
    dropped = replace(SKINNED, skin=replace(SKINNED.skin, values=(0,0,1,None,3,3,1)))
    assert compare_trials(BARE,dropped) == joint and bridge(dropped)[1][3] is None
    dropped_joint = replace(SKINNED, joint=replace(SKINNED.joint, values=(0,0,None,3,3,2,1)))
    assert compare_trials(BARE,dropped_joint)[2] is None and bridge(dropped_joint)[1][2] is None
    for invalid in (
        lambda: typed_delta(BARE.joint, SKINNED.skin),
        lambda: compare_trials(BARE, replace(SKINNED, command=(0,1,4,5,3,1,0))),
        lambda: compare_trials(BARE, replace(SKINNED, clock="device-clock")),
        lambda: compare_trials(BARE, replace(SKINNED, joint=replace(SKINNED.joint, times=(1,11,21,31,41,51,61)))),
        lambda: compare_trials(BARE, replace(SKINNED, joint=replace(SKINNED.joint, reference="mirror"))),
        lambda: bridge(replace(SKINNED, skin=replace(SKINNED.skin, landmark="cheek"))),
    ):
        try:
            invalid()
        except ValueError:
            continue
        raise AssertionError("incomparable measurement accepted")
    return joint, prediction, residual


def save(path, joint, prediction, residual):
    with path.open("x", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(("report_ms","shared_input_toy_deg","bare_J_toy_deg","skinned_J_toy_deg",
                    "J_delta_toy_deg","predicted_L_toy_mm","observed_L_toy_mm","L_residual_toy_mm"))
        for row in zip(TIMES, COMMAND, BARE.joint.values, SKINNED.joint.values,
                       joint, prediction, SKINNED.skin.values, residual):
            w.writerow(row)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", type=Path, help="new output file only")
    args = ap.parse_args()
    joint, prediction, residual = audit()
    print("SYNTHETIC ONLY; no measured hardware or material")
    print("joint loaded-minus-bare:", joint)
    print("lip prediction from declared model:", prediction)
    print("lip observed-minus-predicted:", residual)
    print("first qualifying sample (joint >=3): bare 20 ms, skinned 30 ms")
    print("first qualifying lip lift sample (toy_mm >=3): 40 ms; not the same event")
    if args.csv:
        save(args.csv, joint, prediction, residual)
    print("checks passed")
