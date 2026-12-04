from fractions import Fraction
import json
from pathlib import Path


def review(contract, rows):
    by_key = {}
    for key, generation, span, baseline, observed in rows:
        if generation != contract["generation"] or span != contract["span"]:
            return "wrong-scope", (), None, None
        if key in by_key:
            return "duplicate", (), None, None
        if key not in contract["cases"]:
            return "extra", (), None, None
        by_key[key] = (baseline, observed)
    if any(key not in by_key or None in by_key[key] for key in contract["cases"]):
        return "incomplete", (), None, None
    values = tuple(by_key[k][1] - by_key[k][0] for k in contract["cases"])
    mean = Fraction(sum(values), len(values))
    peak = max(values)
    return ("paper-within" if peak <= contract["cap"] else "peak-over"), values, mean, peak


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    data = load()
    for name, observations in data["modes"].items():
        status, deltas, mean, peak = review(data["contract"], [[*p, v] for p, v in zip(data["pairs"], observations)])
        print(f"{name}: {status}; changes={deltas} mean={mean} peak={peak}")
