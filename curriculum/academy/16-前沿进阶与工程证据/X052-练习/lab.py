import argparse
from collections import defaultdict
from itertools import product
import json
from pathlib import Path

ALPHABET = "ABC"
CASES = {
    "clean": "ABCAABC",
    "plateau": "AAABBCCABC",
    "restart": "ABABC",
    "unfinished": "CABCAB",
    "one_gap": "AB?ABC",
    "two_gaps": "A??C",
    "constant": "AAAA",
    "left_unknown": "?BC",
    "right_unknown": "AB?",
}


def scan(word):
    # A ready; B marks ordered visit; C closes and disarms. Indices are zero-based.
    armed = visited = False
    confirmed = []
    for i, state in enumerate(word):
        if state == "A":
            armed, visited = True, False
        elif state == "B":
            visited = armed
        elif state == "C":
            if armed and visited:
                confirmed.append(i)
            armed = visited = False
        else:
            raise ValueError("unknown resolved symbol")
    return tuple(confirmed)


def solve(word):
    if not word or any(s not in ALPHABET + "?" for s in word):
        raise ValueError("invalid trace grid")
    domains = (ALPHABET if s == "?" else s for s in word)
    grouped = defaultdict(int)
    closing_sets = []
    for resolved in product(*domains):
        closing = scan(resolved)
        closing_sets.append(set(closing))
        grouped[len(closing)] += 1
    counts = sorted(grouped)
    return {"word": word, "counts": counts, "multiplicities": [grouped[k] for k in counts],
            "forced_closings": sorted(set.intersection(*closing_sets)),
            "possible_closings": sorted(set.union(*closing_sets))}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--new-dir", type=Path, required=True)
    args = parser.parse_args()
    report = {k: solve(word) for k, word in CASES.items()}
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
