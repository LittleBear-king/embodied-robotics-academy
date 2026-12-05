"""Finite paper exercise; no external inputs or services."""
from argparse import ArgumentParser
from collections import Counter
from itertools import permutations, product
from json import dumps
from pathlib import Path

VALUES = ((8, 3), (5, 3), (4, 3), (4, 1))
SELECTED = ("a", "a", "b", "a")
SLOTS = tuple((i, side) for i in range(4) for side in ("a", "b"))


def assignments():
    return [tuple(a) for a in product(("a", "b"), repeat=4)]


def score(a):
    return sum(x-y if arm == "a" else y-x for arm, (x, y) in zip(a, VALUES))


def restore(roster, reverse, records):
    if len(roster) != len(set(roster)):
        raise ValueError("repeated slot")
    if len(reverse) != len(roster) or set(reverse.values()) != set(roster):
        raise ValueError("not a bijection")
    result = {}
    for alias, value in records:
        if alias not in reverse:
            raise ValueError("alias outside roster")
        if alias in result:
            raise ValueError("repeated observation")
        if type(value) is not int:
            raise ValueError("value not integer")
        result[alias] = value
    return {reverse[alias]: result.get(alias) for alias in reverse}


def experiment():
    out = {}
    observed = score(SELECTED)
    null = Counter(map(score, assignments()))
    paired = [(s, VALUES[s[0]][s[1] == "b"]) for s in SLOTS]
    aliases = tuple("cue" + str(i) for i in range(8))
    invariant = 0
    for layout in permutations(aliases):
        m = dict(zip(layout, SLOTS))
        restored = restore(SLOTS, m, list(reversed([(name, v) for name, (_, v) in zip(layout, paired)])))
        if restored != dict(paired):
            raise RuntimeError("changed under alias permutation")
        invariant += 1
    initial = dict(zip(aliases, SLOTS))
    one_missing = restore(SLOTS, initial, [(n, v) for n, (_, v) in zip(aliases[:-1], paired)])
    rejects = 0
    for mapping, rows in [
        ({**initial, aliases[0]: SLOTS[1]}, []),
        (initial, [(aliases[0], 1), (aliases[0], 1)]),
        (initial, [("ghost", 1)]),
        (initial, [(aliases[0], True)]),
        (dict(list(initial.items())[:-1]), []),
    ]:
        try:
            restore(SLOTS, mapping, rows)
        except ValueError:
            rejects += 1
        else:
            raise RuntimeError("invalid alias case accepted")
    out["alias"] = {"bijections": invariant, "missing": sum(v is None for v in one_missing.values()), "rejects": rejects}
    out["randomization"] = {"observed_numerator": observed, "units": 4, "frequency": sorted(null.items()), "one_sided_count": sum(v for k,v in null.items() if k >= observed), "two_sided_count": sum(v for k,v in null.items() if abs(k) >= abs(observed)), "sample_space": sum(null.values())}
    reversed_selected = tuple("b" if arm == "a" else "a" for arm in SELECTED)
    coupled = sorted(map(score, (SELECTED, reversed_selected)))
    out["coupled_design"] = {"possibilities": coupled,
        "one_sided_count": sum(n >= observed for n in coupled), "sample_space": len(coupled)}
    truth = {slot: SELECTED[slot[0]] == slot[1] for slot in SLOTS}
    visible = [(alias, truth[slot]) for alias, slot in initial.items()]
    relabeled_mapping = dict(zip(reversed(aliases), SLOTS))
    relabeled_visible = [(alias, bit) for alias, (_, bit) in zip(reversed(aliases), visible)]
    def accuracy(mapping, view, use_bit):
        return [sum((bit if use_bit else True) == truth[mapping[a]] for a, bit in view), len(view)]
    mismatched_rows = [(n, v) for n, (_, v) in zip(aliases, paired)]
    head, tail = mismatched_rows[0], mismatched_rows[-1]
    mismatched_rows[0], mismatched_rows[-1] = (head[0], tail[1]), (tail[0], head[1])
    mismatched = restore(SLOTS, initial, mismatched_rows)
    wrong_score = sum(v if truth[slot] else -v for slot, v in mismatched.items())
    out["label_audit"] = {
        "fixed_circular_guess": accuracy(initial, visible, False),
        "metadata_bit_guess": accuracy(initial, visible, True),
        "metadata_bit_guess_after_alias_relabel": accuracy(relabeled_mapping, relabeled_visible, True),
        "score_after_consistent_rename": sum(v if truth[slot] else -v for slot, v in restored.items()),
        "score_after_inconsistent_rename": wrong_score,
        "all_scores_sum_before_and_after_mismatch": [sum(dict(paired).values()), sum(mismatched.values())],
    }
    return out


def main():
    parser = ArgumentParser()
    parser.add_argument("--new-dir", type=Path, required=True)
    args = parser.parse_args()
    result = experiment()
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(dumps(result, indent=2, sort_keys=True)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
