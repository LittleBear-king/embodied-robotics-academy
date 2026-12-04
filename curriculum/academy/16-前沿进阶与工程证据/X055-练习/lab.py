import argparse
from fractions import Fraction
import json
from pathlib import Path

GOAL = (6, 8)
START = (1, 2)
CASES = {
    "forward": ((4, 6), "paper"),
    "reverse": ((-2, -2), "paper"),
    "perpendicular": ((-3, 5), "paper"),
    "mirror_label": ((-3, 6), "paper"),
    "zero": ((1, 2), "paper"),
    "rotated_known": ((-6, 4), "quarter_turn"),
    "unknown_frame": ((4, 6), "unknown"),
}
PATHS = {
    "direct": [(1, 2), (4, 6)],
    "detour": [(1, 2), (4, 2), (4, 6)],
    "return": [(1, 2), (4, 6), (1, 2)],
}


def subtract(a, b):
    return tuple(x - y for x, y in zip(a, b))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def measures(displacement):
    length2 = dot(displacement, displacement)
    projected = dot(displacement, GOAL)
    residual = subtract(displacement, GOAL)
    return {"vector": list(displacement), "length2": length2, "dot": projected,
            "projection_coeff": str(Fraction(projected, dot(GOAL, GOAL))),
            "goal_residual2": dot(residual, residual),
            "direction": ("stationary" if length2 == 0 else "positive" if projected > 0 else
                          "negative" if projected < 0 else "transverse")}


def case(end, frame):
    if frame == "unknown":
        return {"input_end": list(end), "frame": frame, "metrics": None}
    if frame == "quarter_turn":
        end_paper = end[1], -end[0]
    elif frame == "paper":
        end_paper = end
    else:
        raise ValueError("unsupported identity")
    return {"input_end": list(end), "frame": frame, "metrics": measures(subtract(end_paper, START))}


def path_card(points):
    segments = [subtract(b, a) for a, b in zip(points, points[1:])]
    return {"segment_squared": [dot(v, v) for v in segments],
            "net": measures(subtract(points[-1], points[0]))}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", type=Path, required=True)
    args = cli.parse_args()
    report = {"start": list(START), "goal_vector": list(GOAL),
              "cases": {k: case(*args) for k, args in CASES.items()},
              "paths": {k: path_card(points) for k, points in PATHS.items()}}
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
