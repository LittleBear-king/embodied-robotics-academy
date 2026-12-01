"""Auditable synthetic identification worksheet; never read or drive hardware."""
import csv
from fractions import Fraction as F
from hashlib import sha256
import io
from pathlib import Path

RAW = Path(__file__).with_name("raw_synthetic.csv")
TEMP = {"cold": (22, 24), "warm": (47, 49)}  # fixture contract, not real thresholds


def parse(rows):
    clean = []
    ids = set()
    for row in rows:
        name, group, split = row["id"], row["stratum"], row["split"]
        if not name or name in ids:
            raise ValueError("blank or duplicate raw identifier")
        ids.add(name)
        if row["reference"] != "joint":
            raise ValueError("reference not joint")
        if group not in TEMP or split not in {"fit", "holdout"}:
            raise ValueError("unknown stratum or split")
        temp, amps, speed, torque = (
            F(row[key]) for key in ("housing_c", "current_axis_a", "omega_rad_s", "torque_nm")
        )
        lo, hi = TEMP[group]
        if not lo <= temp <= hi:
            raise ValueError("temperature outside stratum")
        if speed <= 0:
            raise ValueError("only synthetic positive-speed windows supported")
        clean.append((name, group, split, temp, (amps, speed, F(1)), torque))
    return clean


def load(text):
    return parse(csv.DictReader(io.StringIO(text)))


def solve3(aug):
    # Exact Gauss-Jordan elimination keeps rank failures visible on this tiny fixture.
    for col in range(3):
        pivot = next((i for i in range(col, 3) if aug[i][col]), None)
        if pivot is None:
            raise ValueError("rank deficiency in fit rows")
        aug[col], aug[pivot] = aug[pivot], aug[col]
        unit = aug[col][col]
        aug[col] = [v / unit for v in aug[col]]
        for i in range(3):
            if i != col:
                factor = aug[i][col]
                aug[i] = [a - factor * b for a, b in zip(aug[i], aug[col])]
    return tuple(row[-1] for row in aug)


def build(rows):
    report = {}
    for group in TEMP:
        usable = [r for r in rows if r[1] == group]
        fit = [r for r in usable if r[2] == "fit"]
        holdout = [r for r in usable if r[2] == "holdout"]
        if not holdout:
            raise ValueError(f"{group}: no holdout")
        aug = [[sum(r[4][i] * r[4][j] for r in fit) for j in range(3)] +
               [sum(r[4][i] * r[5] for r in fit)] for i in range(3)]
        coeff = solve3(aug)
        error = lambda r: r[5] - sum(a * b for a, b in zip(r[4], coeff))
        report[group] = {
            "coeff": coeff,
            "temperature_extent": (min(r[3] for r in usable), max(r[3] for r in usable)),
            "fit_ids": tuple(r[0] for r in fit),
            "fit_error": {r[0]: error(r) for r in fit},
            "holdout_error": {r[0]: error(r) for r in holdout},
            "unidentifiable": ("offset_vs_coulomb", "winding_temperature", "zero_or_negative_speed"),
        }
    return report


if __name__ == "__main__":
    raw = RAW.read_bytes()
    print("SYNTHETIC ONLY; raw sha256:", sha256(raw).hexdigest())
    for group, result in build(load(raw.decode("utf-8"))).items():
        print(group)
        for key, value in result.items():
            print(f"  {key}: {value}")
