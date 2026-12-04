import argparse
from collections import defaultdict
from itertools import product
import json
from pathlib import Path


def first_plateau(states):
    eligible = False
    run = 0
    for slot, state in enumerate(states):
        if state == "R":
            eligible = True
            run = 0
        elif state == "I":
            if eligible:
                run += 1
                if run == 3:
                    return slot - 2, slot
        else:
            raise ValueError("invalid resolved symbol")
    return None


def solve(word):
    if not word or any(s not in "RI?" for s in word):
        raise ValueError("invalid grid")
    tally = defaultdict(int)
    for resolved in product(*("RI" if state == "?" else state for state in word)):
        tally[first_plateau(resolved)] += 1
    pairs = sorted(pair for pair in tally if pair is not None)
    no_witness = tally.get(None, 0)
    return {"word": word, "possible_pairs": [list(pair) for pair in pairs],
            "pair_counts": [tally[pair] for pair in pairs], "without_witness": no_witness,
            "class": ("not-witnessed" if not pairs else "conditional" if no_witness else
                      "exact" if len(pairs) == 1 else "bounded")}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", type=Path, required=True)
    args = cli.parse_args()
    words = {"clean": "RRIIII", "interrupt": "RIIRIII", "right_edge": "RII",
             "left_cut": "IIII", "gap_early": "RI?III", "gap_tail": "RII?",
             "double_gap": "RI??II", "resumes": "RIIIRI"}
    report = {"rule": {"streak": 3, "previous_R": True, "slot_base": 0},
              "scenes": {k: solve(w) for k, w in words.items()}}
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
