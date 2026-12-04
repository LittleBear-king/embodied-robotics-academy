import argparse
from itertools import product
import json
from pathlib import Path

LIMIT = 4
CASES = {
    "at_budget": ((2,), 3, "QFGG"),
    "late": ((2,), 3, "QFGQGG"),
    "split_gate": ((2,), 3, "QFQF"),
    "short": ((2,), 3, "QG"),
    "ambiguous_onset": ((1, 3), 4, "NGG"),
    "hole_before": ((1,), 3, "G?GG"),
    "hole_at_tail": ((1,), 3, "NG?"),
    "alien_clock": (None, 3, "GG"),
}


def scenario(onsets, first, letters):
    if onsets is None:
        return {"evidence": "uncomparable", "durations": None, "right_censor_ages": None,
                "verdicts": None}
    if not letters or not onsets or max(onsets) >= first or any(ch not in "GQFN?" for ch in letters):
        raise ValueError("invalid paper fixture")
    durations, censor_ages, verdicts = set(), set(), set()
    end = first + len(letters) - 1
    gates = ((False, True) if ch == "?" else (ch == "G",) for ch in letters)
    for states in product(*gates):
        seen = next((first + i for i in range(1, len(states)) if states[i-1] and states[i]), None)
        for onset in onsets:
            if seen is None:
                age = end - onset
                censor_ages.add(age)
                verdicts.add("miss" if age >= LIMIT else "unknown")
            else:
                age = seen - onset
                durations.add(age)
                verdicts.add("pass" if age <= LIMIT else "miss")
    evidence = ("conditional" if durations and censor_ages else "right-censored" if censor_ages
                else "exact" if len(durations) == 1 else "bounded")
    return {"evidence": evidence, "durations": sorted(durations), "right_censor_ages": sorted(censor_ages),
            "verdicts": sorted(verdicts)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--new-dir", type=Path, required=True)
    args = parser.parse_args()
    report = {"deadline": LIMIT, "cases": {name: scenario(*fixture) for name, fixture in CASES.items()}}
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
