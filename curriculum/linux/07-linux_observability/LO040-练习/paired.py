"""Fictional two-column capability/cross-version accounting."""
import argparse
import json
from collections import Counter
from itertools import product

CASES = {
    "A": "wake", "B": "wake", "C": "resume", "D": "wake",
    "E": "wake", "F": "wake", "G": "wake", "H": "resume",
}
ROWS = {
    "paper-P": {
        "A": ("received", "micro", 5), "B": ("received", "micro", 7),
        "C": ("gap", None, None), "D": ("lost", None, None),
        "E": ("pending", None, None), "F": ("received", "mystery", 7),
        "G": ("received", "micro", 0), "H": ("gap", None, None),
    },
    "paper-Q": {
        "A": ("received", "nano", 5000), "B": ("received", "nano", 9000),
        "C": ("received", "nano", 1000), "D": ("lost", None, None),
        "E": ("pending", None, None), "F": ("received", "nano", 3000),
        "G": ("received", "nano", 0), "H": ("received", "nano", 6000),
    },
}
KINDS = {"paper-P": {"wake"}, "paper-Q": {"wake", "resume"}}
SCALES = {"micro": 1000, "nano": 1}


def normalize(covers, evidence, schema, value):
    if not covers:
        if evidence != "gap":
            return "conflict", None
        return "no-coverage", None
    if evidence == "gap":
        return "conflict", None
    if evidence == "lost":
        return "confirmed-loss", None
    if evidence == "pending":
        return "pending", None
    if evidence == "received":
        if schema in SCALES:
            return "usable", value * SCALES[schema]
        return "unsupported", None
    raise ValueError("unknown evidence")


def replay(rows):
    if set(rows) != set(KINDS):
        raise ValueError("missing column")
    normalized, counts, eligible = {}, {}, {}
    for platform, tickets in rows.items():
        if set(tickets) != set(CASES):
            raise ValueError("roster mismatch")
        eligible[platform] = sum(k in KINDS[platform] for k in CASES.values())
        normalized[platform] = {
            tag: normalize(CASES[tag] in KINDS[platform], *row)
            for tag, row in tickets.items()
        }
        counts[platform] = dict(Counter(s for s, _ in normalized[platform].values()))
    p, q = normalized["paper-P"], normalized["paper-Q"]
    pairs = {tag: q[tag][1] - p[tag][1] for tag in CASES
             if p[tag][0] == q[tag][0] == "usable"}
    return {"normalized": normalized, "eligible": eligible,
            "counts": counts, "paired_q_minus_p": pairs, "roster_count": len(CASES)}


def check(test, label):
    if not test:
        raise SystemExit(label)


def report():
    r = replay(ROWS)
    check(r["paired_q_minus_p"] == {"A": 0, "B": 2000, "G": 0}, "pairs")
    check(r["eligible"] == {"paper-P": 6, "paper-Q": 8}, "eligible")
    check(r["counts"]["paper-P"] ==
          {"usable": 3, "no-coverage": 2, "confirmed-loss": 1,
           "pending": 1, "unsupported": 1}, "P totals")
    check(r["counts"]["paper-Q"] ==
          {"usable": 6, "confirmed-loss": 1, "pending": 1}, "Q totals")
    p, q = (r["normalized"][n] for n in ("paper-P", "paper-Q"))
    check(sum(v for _, v in p.values() if v is not None) * 6 ==
          sum(v for _, v in q.values() if v is not None) * 3, "unpaired means")
    changed = {name: dict(reversed(tuple(t.items()))) for name, t in ROWS.items()}
    check(replay(changed) == r, "order dependence")
    try:
        replay({"paper-P": dict(list(ROWS["paper-P"].items())[1:]), "paper-Q": ROWS["paper-Q"]})
    except ValueError:
        pass
    else:
        raise SystemExit("incomplete roster was accepted")
    table = {
        False: {"gap": "no-coverage", "lost": "conflict",
                "pending": "conflict", "received": "conflict"},
        True: {"gap": "conflict", "lost": "confirmed-loss",
               "pending": "pending", "received": "decode"},
    }
    lattice = 0
    for covers, mark, schema, v in product(table, table[True], ("micro", "nano", "mystery"), (0, 5, 9)):
        state = table[covers][mark]
        expected = (state, None)
        if state == "decode":
            expected = {"micro": ("usable", v * 1000),
                        "nano": ("usable", v), "mystery": ("unsupported", None)}[schema]
        check(normalize(covers, mark, schema, v) == expected, "grid")
        lattice += 1
    check(lattice == 72, "grid population")
    r.update({"independent_grid": lattice, "check_groups": 8})
    return r


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
