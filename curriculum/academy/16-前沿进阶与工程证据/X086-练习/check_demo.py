"""Paper oracle. Neither imports nor evaluates the candidate lab."""
from json import loads
from pathlib import Path
from sys import argv
from collections import Counter
from math import factorial

d = loads(Path(argv[1]).read_text(encoding="utf-8"))
# Two differences of 5 and 1 give +/-6 and +/-4; independently
# 2 and 3 give +/-5 and +/-1. Take the sixteen cross-sums.
freq = Counter(a+b for a in (6,4,-4,-6) for b in (5,1,-1,-5))
want = {
    "alias": {"bijections": factorial(8), "missing": 1, "rejects": 5},
    "randomization": {"observed_numerator": 9, "units": 4,
                      "frequency": [[k, v] for k,v in sorted(freq.items())],
                      "one_sided_count": 2, "two_sided_count": 4, "sample_space": 16},
    "coupled_design": {"possibilities": [-9,9], "one_sided_count": 1, "sample_space": 2},
    "label_audit": {"fixed_circular_guess": [4,8], "metadata_bit_guess": [8,8],
                    "metadata_bit_guess_after_alias_relabel": [8,8], "score_after_consistent_rename": 9,
                    "score_after_inconsistent_rename": -5,
                    "all_scores_sum_before_and_after_mismatch": [31,31]},
}
if d != want:
    raise SystemExit(f"paper oracle disagreement: {d!r}")
print("X086 paper oracle passed")
