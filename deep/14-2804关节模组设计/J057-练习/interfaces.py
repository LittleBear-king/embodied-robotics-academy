"""Fictional connector records only; not a pinout or live protocol tool."""
from dataclasses import dataclass
from fractions import Fraction as F


CONTACTS = ("ANGLE_TAG", "THERM_TAG", "REFERENCE_TAG", "PRESENCE_TAG")


def normalize(labels, orientation):
    if orientation not in {"paper-front", "paper-reverse"}:
        raise ValueError("unknown drawing viewpoint")
    if not isinstance(labels, tuple) or len(labels) != len(CONTACTS):
        raise ValueError("incomplete paper witness")
    return labels if orientation == "paper-front" else labels[::-1]


def connector_statement(labels, orientation):
    return "paper_labels_match" if normalize(labels, orientation) == CONTACTS else "label_mismatch"


@dataclass(frozen=True)
class Observation:
    event: str
    angle_code: int | None
    frame_integrity: bool
    thermal_code: int | None
    recent: bool
    reference_known: bool
    presence_witness: bool | None


def assess(expected, obs):
    if obs.event != expected:
        return {"angle": "wrong_event", "thermal": "wrong_event", "presence": "unknown"}
    presence = {True: "paper_present", False: "paper_absent", None: "unknown"}[obs.presence_witness]
    report = {"presence": presence}
    if not obs.recent:
        report.update(angle="stale", thermal="stale")
    elif not obs.reference_known:
        report.update(angle="reference_unverified", thermal="reference_unverified")
    else:
        if obs.angle_code is None:
            report["angle"] = "no_frame_evidence"
        elif (not obs.frame_integrity or type(obs.angle_code) is not int
              or not 0 <= obs.angle_code <= 15):
            report["angle"] = "invalid_paper_frame"
        else:
            report["angle"] = F(obs.angle_code, 16)
        if obs.thermal_code is None:
            report["thermal"] = "no_thermal_evidence"
        elif type(obs.thermal_code) is not int or not 0 < obs.thermal_code < 63:
            report["thermal"] = "thermal_outside_toy_domain"
        else:
            report["thermal"] = F(obs.thermal_code - 24, 2)
    return report


if __name__ == "__main__":
    print("PAPER IDENTITIES ONLY. No wiring or device access.")
    print(connector_statement(CONTACTS[::-1], "paper-reverse"))
    for o in (Observation("A", 5, True, 32, True, True, None),
              Observation("A", 5, False, 32, True, True, True),
              Observation("A", None, False, 63, True, True, None),
              Observation("B", 5, True, 32, True, True, False)):
        print(assess("A", o))
