import argparse
from fractions import Fraction
import json
from pathlib import Path


PLAN = {
    "A": ("PPPP", "PPPF", "PPPF", "PPP?", "PFPP", None),
    "B": ("PPPP", "PPPP", "PPPP", "PFPF", "PP?P", None),
}


def gate(word):
    if "F" in word:
        return "fail"
    return "unknown" if "?" in word else "pass"


def distribution(statuses):
    return {s: statuses.count(s) for s in ("pass", "fail", "unknown")}


def grade(cards):
    local, terminal, whole, steps = [], [], [], []
    for card in cards:
        word = "????" if card is None else card
        if len(word) != 4 or any(s not in "PF?" for s in word):
            raise ValueError("invalid paper card")
        local.append(gate(word[:3]))
        terminal.append(gate(word[3:]))
        whole.append(gate(word))
        steps.extend(word[:3])
    n = len(cards)
    yes = whole.count("pass")
    maybe = whole.count("unknown")
    positives = steps.count("P")
    uncertain = steps.count("?")
    return {"cards": list(cards), "prefix": distribution(local), "endpoint": distribution(terminal),
            "whole": distribution(whole), "whole_rows": whole,
            "whole_rate": [str(Fraction(q, n)) for q in (yes, yes + maybe)],
            "local_cell_rate": [str(Fraction(q, 3*n)) for q in (positives, positives + uncertain)],
            "missing_cards": sum(card is None for card in cards)}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", type=Path, required=True)
    args = cli.parse_args()
    report = {name: grade(cards) for name, cards in PLAN.items()}
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2)+"\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
