from argparse import ArgumentParser
from dataclasses import dataclass, replace
from fractions import Fraction
from pathlib import Path
import csv
import sys

U = (0, 1, 2, 3, 4)


@dataclass(frozen=True)
class Run:
    name: str
    load_label: str
    material_label: str
    positions: tuple
    external_zero: int | None = 0
    times: tuple = (0, 20, 40, 60, 80)
    commands: tuple = U
    point: str = "surface-L"
    unit: str = "synthetic-length"
    phase: str = "outbound"


def make(load, material, intercept, slope):
    return Run(load + material, load, material, tuple(intercept + slope*u for u in U))


BASE = (make("low", "A", 2, 3), make("high", "A", 7, 3),
        make("low", "B", 2, 5), make("high", "B", 7, 5))


def blocked(a, b):
    for field in ("point", "unit", "phase", "commands", "times"):
        if getattr(a, field) != getattr(b, field):
            return field
    if a.commands != U or len(a.times) != len(U):
        return "grid"
    for run in (a, b):
        if len(run.positions) != len(U):
            return "grid"
        if any(p is None for p in run.positions):
            return "missing"
    return ""


def compare(a, b):
    if reason := blocked(a, b):
        return (reason, None, None, None, None)
    if a.load_label != b.load_label and a.material_label != b.material_label:
        contrast = "confounded"
    elif a.load_label != b.load_label:
        contrast = "load"
    elif a.material_label != b.material_label:
        contrast = "material-label"
    else:
        contrast = "repeat"
    raw_delta = b.positions[0] - a.positions[0]
    witnessed = None
    if a.external_zero is not None and b.external_zero is not None:
        witnessed = raw_delta - (b.external_zero - a.external_zero)
    d = tuple((y-b.positions[0])-(x-a.positions[0])
              for x, y in zip(a.positions, b.positions))
    steps = tuple(v-u for u, v in zip(d, d[1:]))
    slope_delta = Fraction(steps[0]) if len(set(steps)) == 1 else None
    return contrast, raw_delta, witnessed, d, slope_delta


low_a, high_a, low_b, high_b = BASE
CASES = (
    ("load-within-A", low_a, high_a, ("load", 5, 5, (0,0,0,0,0), 0)),
    ("load-within-B", low_b, high_b, ("load", 5, 5, (0,0,0,0,0), 0)),
    ("label-at-low", low_a, low_b, ("material-label", 0, 0, (0,2,4,6,8), 2)),
    ("label-at-high", high_a, high_b, ("material-label", 0, 0, (0,2,4,6,8), 2)),
    ("diagonal", low_a, high_b, ("confounded", 5, 5, (0,2,4,6,8), 2)),
    ("shift-reference", low_a, replace(high_a, external_zero=5),
     ("load", 5, 0, (0,0,0,0,0), 0)),
    ("unknown-reference", low_a, replace(high_a, external_zero=None),
     ("load", 5, None, (0,0,0,0,0), 0)),
    ("wrong-point", low_a, replace(high_a, point="surface-R"),
     ("point", None, None, None, None)),
    ("wrong-unit", low_a, replace(high_a, unit="pixel"),
     ("unit", None, None, None, None)),
    ("wrong-phase", low_a, replace(high_a, phase="return"),
     ("phase", None, None, None, None)),
    ("wrong-time", low_a, replace(high_a, times=(0,10,20,30,40)),
     ("times", None, None, None, None)),
    ("wrong-grid", low_a, replace(high_a, commands=(0,1,2,4,5)),
     ("commands", None, None, None, None)),
    ("missing-zero", low_a, replace(high_a, positions=(None,10,13,16,19)),
     ("missing", None, None, None, None)),
    ("missing-middle", low_a, replace(high_a, positions=(7,10,None,16,19)),
     ("missing", None, None, None, None)),
    ("nonlinear", low_a, replace(high_a, positions=(7,10,13,16,23)),
     ("load", 5, 5, (0,0,0,0,4), None)),
    ("hidden-gain", low_a, replace(high_a, positions=(7,11,15,19,23)),
     ("load", 5, 5, (0,1,2,3,4), 1)),
)


def cell(value):
    return "unknown" if value is None else value


def svg():
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="295" viewBox="0 0 760 295">',
             '<rect width="760" height="295" fill="white"/>']
    colors = ("#1461a8", "#bf590f", "#35733a", "#9f2561")
    for centered, offset in ((False, 34), (True, 408)):
        lines += [f'<text x="{offset}" y="22">{"Own-zero displacement" if centered else "Raw position"}</text>',
                  f'<path d="M{offset} 40v175h300" fill="none" stroke="black"/>',
                  f'<text x="{offset}" y="239">command 0, 1, 2, 3, 4; common y scale</text>']
        for i, r in enumerate(BASE):
            xy = " ".join(f"{offset+70*u},{215-6*(v-(r.positions[0] if centered else 0))}"
                          for u, v in zip(U, r.positions))
            dash = ' stroke-dasharray="8 5"' if i % 2 else ''
            lines.append(f'<polyline aria-label="{r.name}" points="{xy}" fill="none" stroke="{colors[i]}" stroke-width="3"{dash}/>')
    for i, r in enumerate(BASE):
        lines.append(f'<text x="{36+150*i}" y="270" fill="{colors[i]}">{r.name}</text>')
    return "\n".join(lines + ["</svg>", ""])


def main():
    parser = ArgumentParser()
    parser.add_argument("--new-dir", type=Path)
    args = parser.parse_args()
    rows = []
    for name, a, b, expected in CASES:
        actual = compare(a, b)
        if actual != expected:
            raise RuntimeError((name, expected, actual))
        status, raw, witnessed, ds, slope = actual
        rows.append((name, status, cell(raw), cell(witnessed),
                     *(ds if ds is not None else ("unknown",)*len(U)), cell(slope)))
    header = ("case", "status", "raw_zero_delta", "witnessed_zero_delta",
              *(f"centered_delta_u{i}" for i in U), "centered_slope_delta")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    if args.new_dir is not None:
        args.new_dir.mkdir()
        with (args.new_dir / "contrasts.csv").open("x", encoding="utf-8", newline="") as f:
            out = csv.writer(f, lineterminator="\n")
            out.writerow(header)
            out.writerows(rows)
        with (args.new_dir / "trajectories.csv").open("x", encoding="utf-8", newline="") as f:
            out = csv.writer(f, lineterminator="\n")
            out.writerow(("run", "synthetic_load", "material_label", "time_ms", "command",
                          "raw_position", "external_zero", "own_zero_displacement"))
            for r in BASE:
                for t, u, p in zip(r.times, r.commands, r.positions):
                    out.writerow((r.name, r.load_label, r.material_label, t, u,
                                  p, r.external_zero, p-r.positions[0]))
        with (args.new_dir / "curves.svg").open("x", encoding="utf-8") as f:
            f.write(svg())


if __name__ == "__main__":
    main()
