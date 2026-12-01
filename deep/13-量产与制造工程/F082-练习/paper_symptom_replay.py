"""Five synthetic symptom rows, no real conditions, activity, repair or testing."""
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Evidence:
    token: str
    kind: str
    window: str | None
    method: str | None
    event: str | None


DEFINITIONS = ("LINK_TAG", "MOTION_TAG", "SURFACE_TAG", "TIMING_TAG", "NOTE_TAG")


def replay(original, follow):
    if original.kind not in DEFINITIONS or follow.kind not in DEFINITIONS:
        return "UNKNOWN_DEFINITION"
    if original.event != "reported" or None in (original.window, follow.window, original.method, follow.method):
        return "UNKNOWN_COVERAGE"
    if (original.token, original.kind, original.window, original.method) != (
            follow.token, follow.kind, follow.window, follow.method):
        return "NOT_COMPARABLE"
    if follow.event == "observed":
        return "OBSERVED_IN_PAPER_REPLAY"
    if follow.event == "looked-not-observed":
        return "NOT_OBSERVED_IN_DECLARED_PAPER_REPLAY"
    return "UNKNOWN_COVERAGE"


def verify():
    originals = [Evidence("paper-"+str(i), tag, "scope-A", "observer-v1", "reported")
                 for i, tag in enumerate(DEFINITIONS)]
    following = [
        replace(originals[0], event="observed"),
        replace(originals[1], event="looked-not-observed"),
        replace(originals[2], event=None),
        replace(originals[3], event="looked-not-observed", window="scope-B"),
        replace(originals[4], event="looked-not-observed", method=None),
    ]
    # Hand-stated expected outcome for each distinct evidence situation.
    expected = ("OBSERVED_IN_PAPER_REPLAY", "NOT_OBSERVED_IN_DECLARED_PAPER_REPLAY",
                "UNKNOWN_COVERAGE", "NOT_COMPARABLE", "UNKNOWN_COVERAGE")
    assert tuple(replay(a,b) for a,b in zip(originals, following, strict=True)) == expected
    assert replay(originals[0], replace(following[0], token="paper-other")) == "NOT_COMPARABLE"
    assert replay(originals[0], replace(following[0], kind="UNLISTED")) == "UNKNOWN_DEFINITION"
    assert all(a.event == "reported" for a in originals)
    print("PASS: five inert role matches, independent expected states, no coverage never normal and originals preserved")
    print("Synthetic record comparison only; no real procedure, request, reproduction, device or diagnosis.")


if __name__ == "__main__":
    verify()
