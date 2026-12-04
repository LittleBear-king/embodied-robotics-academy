import argparse
from fractions import Fraction
import json
from pathlib import Path

LOW, HIGH = -1, 2
CASES = {
    "shared": ("comparable", ((10, 11), (13, 14))),
    "unlinked": ("comparable", ((10, 11), (10, 14), (13, 11), (13, 14))),
    "early": ("comparable", ((10, 7), (10, 8))),
    "late": ("comparable", ((10, 13), (10, 15))),
    "edges": ("comparable", ((10, 9), (10, 12))),
    "equal": ("comparable", ((10, 10),)),
    "cross_epoch": ("cross_epoch", ()),
    "missing_event": ("missing_event", ()),
}


def solve(reason, pairs):
    if reason != "comparable":
        if pairs or reason not in {"cross_epoch", "missing_event"}:
            raise ValueError("invalid evidence state")
        return {"differences": None, "direction": None, "tolerance": None, "reason": reason}
    if not pairs:
        raise ValueError("missing joint evidence")
    errors = sorted({observed - reference for reference, observed in pairs})
    signs = {-1 if e < 0 else 1 if e > 0 else 0 for e in errors}
    direction = {-1: "early", 0: "equal", 1: "late"}.get(next(iter(signs))) if len(signs) == 1 else "mixed"
    passes = [LOW <= e <= HIGH for e in errors]
    status = "all" if all(passes) else "mixed" if any(passes) else "none"
    return {"differences": errors, "direction": direction, "tolerance": status, "reason": reason}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", type=Path, required=True)
    args = cli.parse_args()
    errors = (-2, 2, 0)
    summary = {"errors": list(errors),
               "signed_mean": str(Fraction(sum(errors), len(errors))),
               "absolute_mean": str(Fraction(sum(map(abs, errors)), len(errors))),
               "within": sum(LOW <= e <= HIGH for e in errors)}
    report = {"tolerance": [LOW, HIGH], "scenes": {k: solve(*v) for k, v in CASES.items()},
              "cancellation": summary}
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
