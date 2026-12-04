import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def sweep(base, hump, half_width, obstruction, model_known=True):
    lo, hi = obstruction
    endpoints = sorted((base - half_width, base + half_width))
    if not model_known:
        return None, endpoints
    peak = base + hump
    exact = [min(base, peak)-half_width, max(base, peak)+half_width]
    gap = max(lo-exact[1], exact[0]-hi)
    return ("CLEAR" if gap > 0 else "TOUCH" if gap == 0 else "INTERSECTION"), exact


def bend(chord_half, rise, limit, circular, exact_profile=True):
    if min(chord_half, rise) <= 0 or not circular or not exact_profile or limit is None:
        return None, None
    radius = F(chord_half**2 + rise**2, 2*rise)
    return radius >= limit, str(radius)


def maintenance(slots, tool, same_frame, path_continuous):
    if not same_frame or not path_continuous or any(s is None for s in slots):
        return None
    return all(s > tool for s in slots)


def report():
    cases = {
        "endpoint_only": sweep(8, 8, 1, (12,14), False),
        "hidden_crossing": sweep(8, 8, 1, (12,14)),
        "lower_branch": sweep(8, -8, 1, (12,14)),
        "paper_touch": sweep(8, 3, 1, (12,14)),
        "finite_width": sweep(8, 2, 3, (12,14)),
        "wide_bend": bend(6, 2, 8, True),
        "tight_bend": bend(6, 4, 8, True),
        "points_not_profile": bend(6, 2, 8, False),
        "missing_limit": bend(6, 2, None, True),
        "service_ok": maintenance([9,8,10], 7, True, True),
        "service_neck": maintenance([9,7,10], 7, True, True),
        "service_no_visibility": maintenance([9,None,10], 7, True, True),
        "service_no_connector_path": maintenance([9,8,10], 7, True, False),
    }
    grid = []
    for base in range(3,10):
        for hump in range(-3,4):
            for w in range(4):
                grid.append([base,hump,w,*sweep(base,hump,w,(8,11))])
    return {
        "cases": cases, "grid": grid, "evidence": "SYNTHETIC_ONLY",
        "actual_harness": "NOT_CHECKED", "hardware": "NOT_RUN",
        "actual_maintenance": "NOT_CHECKED",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--new-dir", type=Path, required=True)
    args = parser.parse_args()
    results = report()
    args.new_dir.mkdir(exist_ok=False)
    (args.new_dir / "report.json").write_text(json.dumps(results, sort_keys=True, indent=2)+"\n")


if __name__ == "__main__":
    main()
