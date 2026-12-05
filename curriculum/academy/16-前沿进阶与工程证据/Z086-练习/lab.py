import json
import sys
from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path

STATES = (("base", F(1), F(0)), ("offset", F(3, 4), F(1, 2)))
FLAGS = ("fresh", "missing", "stale")

def interpret(raw, low, high, middle, flag, same):
    if flag != "fresh":
        return "not_fresh", None
    if not same:
        return "wrong_era", None
    g = (high - low) / 4
    if g <= 0:
        return "bad_span", None
    b = low
    if abs(middle - (2 * g + b)) > F(1, 8):
        return "bad_check", None
    if not low <= raw <= high:
        return "out_of_range", None
    return "recover", str((raw - b) / g)

def make_report():
    rows = []
    for (era, g, b), x, delta_n, flag, same, flip in product(
        STATES, (-1, 0, 2, 4, 5), (-2, -1, 0, 1, 2), FLAGS,
        (False, True), (False, True)
    ):
        delta = F(delta_n, 8)
        raw = g*x+b if flag == "fresh" else (F(3) if flag == "stale" else None)
        low, high = b, 4*g+b
        if flip:
            low, high = high, low
        mid = 2*g+b+delta
        status, estimate = interpret(raw, low, high, mid, flag, same)
        rows.append(dict(era=era, x=x, delta=str(delta), flag=flag, same=same,
                         flip=flip, raw=None if raw is None else str(raw),
                         low=str(low), high=str(high), mid=str(mid),
                         status=status, estimate=estimate))
    anchors = {
        "three_pair": [str(g*3+b) for _,g,b in STATES],
        "zero_span": interpret(F(1), F(1), F(1), F(1), "fresh", True)[0],
        "one_reference": [str((F(9,4)-b)/g) for g,b in [(F(3,4),F(0)),(F(1),F(-1))]],
        "interval": [str((raw-F(1,2))/F(3,4)) for raw in [F(21,8),F(23,8)]],
    }
    return dict(version="Z086.paper.1", rows=rows, anchors=anchors,
                counts=dict(Counter(row["status"] for row in rows)))

def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: lab.py NEW_DIRECTORY")
    out = Path(sys.argv[1])
    out.mkdir()
    (out/"report.json").write_text(
        json.dumps(make_report(), ensure_ascii=False, sort_keys=True, indent=2)+"\n",
        encoding="utf-8")

if __name__ == "__main__":
    main()
