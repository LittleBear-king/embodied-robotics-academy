"""Pure tabletop ledger over typed, fictional cards. Never interacts with a device."""
from dataclasses import dataclass

SCHEMA = {
    "fault": ("detector", ("bad",)),
    "receipt": ("maintainer", ("accepted",)),
    "pose": ("observer", ("neutral", "off-center")),
}

@dataclass(frozen=True)
class Record:
    uid: str
    trial: str
    phase: str
    witness: str
    start: int
    end: int
    result: str

def evaluate(trial, records):
    by_phase = {}
    by_id = {}
    for row in records:
        if row.trial != trial:
            continue
        criteria = SCHEMA.get(row.phase)
        if (
            not row.uid or criteria is None or row.witness != criteria[0]
            or row.result not in criteria[1]
            or type(row.start) is not int or type(row.end) is not int
            or not 0 <= row.start <= row.end
        ):
            return "conflict"
        if row.uid in by_id:
            if row != by_id[row.uid]:
                return "conflict"
            continue
        if row.phase in by_phase:
            return "conflict"
        by_id[row.uid] = row
        by_phase[row.phase] = row
    if set(by_phase) != set(SCHEMA):
        return "incomplete"
    fault, receipt, pose = (by_phase[phase] for phase in SCHEMA)
    if fault.end >= receipt.start or receipt.end >= pose.start:
        return "incomplete"
    return "review" if pose.result == "neutral" else "hold"
