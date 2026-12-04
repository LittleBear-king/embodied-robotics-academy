"""BF209: produce only synthetic configuration, not media or ratings."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

TONES = (1, 2, 3, 4)
STRATEGIES = ("neutral", "hard_pitch", "independent")
MOUTH = (0, 2, 6, 6, 2)
SYNTHETIC = {
    1: (0, 0, 0, 0, 0),
    2: (0, 0, 1, 2, 2),
    3: (0, -1, -2, -1, 0),
    4: (2, 1, 0, -1, -2),
}
FIELDS = ("naturalness", "expression_fit", "sync", "notes")


def config():
    conditions = tuple(
        {"tone_label": t, "brow_strategy": s,
         "mouth": MOUTH, "audio_request": f"opaque-label-{t}",
         "brow": ((0,) * 5 if s == "neutral" else SYNTHETIC[t]
                  if s == "hard_pitch" else (0, 0, 1, 0, 0))}
        for t, s in product(TONES, STRATEGIES)
    )
    ordered = tuple(sorted(conditions, key=lambda x: sha256(
        f"BF209-v1:{x['tone_label']}:{x['brow_strategy']}".encode()).hexdigest()))
    key = {f"K{i:02}": row for i, row in enumerate(ordered, 1)}
    ids = tuple(key)
    # Reversal balances positions across the two alternative order groups.
    forms = {}
    for label, order in (("A", ids), ("B", ids[::-1])):
        forms[label] = [{"clip_id": k, **dict.fromkeys(FIELDS)} for k in order]
    return forms, key


def validate(forms, key):
    expected = Counter(product(TONES, STRATEGIES))
    assert Counter((r["tone_label"], r["brow_strategy"]) for r in key.values()) == expected
    assert all(tuple(r["mouth"]) == MOUTH for r in key.values())
    for t in TONES:
        matches = [r for r in key.values() if r["tone_label"] == t]
        assert {r["audio_request"] for r in matches} == {f"opaque-label-{t}"}
    assert len({r["audio_request"] for r in key.values()}) == len(TONES)
    assert len({tuple(r["brow"]) for r in key.values() if r["brow_strategy"] == "independent"}) == 1
    assert all(tuple(r["brow"]) == SYNTHETIC[r["tone_label"]]
               for r in key.values() if r["brow_strategy"] == "hard_pitch")
    assert set(forms) == {"A", "B"}
    for rows in forms.values():
        assert Counter(r["clip_id"] for r in rows) == Counter(list(key))
        assert all(set(r) == {"clip_id", *FIELDS} and all(r[k] is None for k in FIELDS)
                   for r in rows)
    assert [r["clip_id"] for r in forms["A"]] == [r["clip_id"] for r in reversed(forms["B"])]


def audit():
    forms, key = config()
    validate(forms, key)
    for modify in (
        lambda form, k: form["A"][0].update(tone_label=1),
        lambda form, k: form["A"][0].update(naturalness=4),
        lambda form, k: form["B"].reverse(),
        lambda form, k: next(iter(k.values())).update(mouth=(0,) * 5),
        lambda form, k: next(iter(k.values())).update(audio_request="mismatched-label"),
    ):
        badf, badk = config()
        modify(badf, badk)
        try:
            validate(badf, badk)
        except AssertionError:
            continue
        raise AssertionError("invalid configuration accepted")
    return forms, key


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--new-dir", type=Path, help="write into a new directory only")
    args = parser.parse_args()
    forms, key = audit()
    if args.new_dir:
        args.new_dir.mkdir()
        for name, rows in forms.items():
            with (args.new_dir / f"form_{name}.json").open("x", encoding="utf-8") as f:
                json.dump(rows, f, indent=2)
                f.write("\n")
        with (args.new_dir / "operator_key.json").open("x", encoding="utf-8") as f:
            json.dump(key, f, indent=2)
            f.write("\n")
    print("4 tone labels × 3 brow strategies; 12 conditions")
    print("same mouth; audio request fixed within tone; 2 reversed blank forms")
    print("no media rendered; no acoustic samples or human ratings")
    print("checks passed")
