"""Synthetic first-sound scheduling evidence; standard library, no sound or devices."""
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Offer:
    earliest_ms: int
    label_ms: int | None
    preparation_ms: int
    offset_ms: int
    max_extra_ms: int
    needs_closure: bool
    mutable_audio: bool = True


@dataclass(frozen=True)
class Pose:
    time_ms: int
    kind: str
    event_id: str
    qualified: bool


def propose(policy, offer):
    if min(offer.preparation_ms, offer.max_extra_ms) < 0:
        raise ValueError("invalid budget or preparation time")
    if policy == "conservative":
        return "scheduled", offer.earliest_ms
    if policy != "delay":
        raise ValueError("unknown policy")
    if not offer.needs_closure:
        return "scheduled", offer.earliest_ms
    if offer.label_ms is None:
        return "label_unknown", None
    ready = offer.label_ms + offer.preparation_ms
    target_audio = max(offer.earliest_ms, ready - offer.offset_ms)
    if target_audio > offer.earliest_ms and not offer.mutable_audio:
        return "audio_committed", None
    if target_audio - offer.earliest_ms > offer.max_extra_ms:
        return "budget_exceeded", None
    return "scheduled", target_audio


def measure(offer, actual_audio, poses, wanted="first"):
    wait = None if actual_audio is None else actual_audio - offer.earliest_ms
    if not offer.needs_closure:
        return wait, "not_applicable", None, None
    if actual_audio is None:
        return None, "presentation_unknown", None, None
    matches = [p.time_ms for p in poses if
               p.kind == "closure" and p.event_id == wanted and p.qualified]
    desired = actual_audio + offer.offset_ms
    if not matches:
        return wait, "closure_unknown", desired, None
    return wait, "measured_in_fixture", desired, min(matches) - desired


BASE = Offer(100, 120, 12, -8, 45, True)
PREPOSE = Pose(90, "prepose", "first", True)
CLOSURE = Pose(132, "closure", "first", True)
OTHER = Pose(91, "closure", "previous", True)
LOW_QUALITY = Pose(92, "closure", "first", False)


def audit():
    poses = (PREPOSE, OTHER, LOW_QUALITY, CLOSURE)
    rows = (
        ("delay", BASE, "delay", 140, poses),
        ("conservative", BASE, "conservative", 100, poses),
        ("over_budget", replace(BASE, label_ms=160), "delay", None, ()),
        ("committed", replace(BASE, mutable_audio=False), "delay", None, ()),
        ("label_missing", replace(BASE, label_ms=None), "delay", None, ()),
        ("closure_missing", BASE, "conservative", 100, poses[:-1]),
        ("nonclosure", replace(BASE, needs_closure=False), "delay", 100, (PREPOSE,)),
        ("no_audio_evidence", BASE, "conservative", None, poses),
        ("presentation_moved", BASE, "delay", 145, poses),
    )
    out = [(name, propose(policy, offer), measure(offer, actual, obs))
           for name, offer, policy, actual, obs in rows]
    assert out == [
        ("delay", ("scheduled", 140), (40, "measured_in_fixture", 132, 0)),
        ("conservative", ("scheduled", 100), (0, "measured_in_fixture", 92, 40)),
        ("over_budget", ("budget_exceeded", None), (None, "presentation_unknown", None, None)),
        ("committed", ("audio_committed", None), (None, "presentation_unknown", None, None)),
        ("label_missing", ("label_unknown", None), (None, "presentation_unknown", None, None)),
        ("closure_missing", ("scheduled", 100), (0, "closure_unknown", 92, None)),
        ("nonclosure", ("scheduled", 100), (0, "not_applicable", None, None)),
        ("no_audio_evidence", ("scheduled", 100), (None, "presentation_unknown", None, None)),
        ("presentation_moved", ("scheduled", 140), (45, "measured_in_fixture", 137, -5)),
    ]
    assert measure(BASE, 100, poses[::-1]) == measure(BASE, 100, poses)
    assert propose("delay", replace(BASE, max_extra_ms=40)) == ("scheduled", 140)
    assert propose("delay", replace(BASE, max_extra_ms=39)) == ("budget_exceeded", None)
    return out


if __name__ == "__main__":
    print("SYNTHETIC presentation and posture evidence; no devices")
    print("case: proposal | extra_wait_ms, evidence, aimed_closure_ms, signed_error_ms")
    for name, plan, metrics in audit():
        print(f"{name}: {plan} | {metrics}")
    print("checks passed")
