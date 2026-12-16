"""Fictional paper grading ledgers. No external inputs."""
from collections import defaultdict
from fractions import Fraction as F
from itertools import product

VERSION = "green"
GROUP = dict(zip("ABCDEFGH", ("blue",)*4 + ("gold",)*4))
SUB = (
    ("s1", "A", "green"), ("s1", "A", "green"),
    ("s2", "B", "green"), ("s3", "C", "green"),
    ("s4", "E", "green"), ("s5", "F", "green"),
    ("s6", "G", "green"), ("s7", "A", "green"),
    ("s8", "X", "green"), ("s9", "D", "older"),
)
REV = (
    ("r1", "A", "green", "first", 1), ("r1", "A", "green", "first", 1),
    ("r2", "A", "green", "first", 1), ("r3", "A", "green", "second", 1),
    ("r4", "B", "green", "first", 0), ("r5", "B", "green", "second", 0),
    ("r6", "C", "green", "first", 1), ("r7", "C", "green", "second", 0),
    ("r8", "E", "green", "first", 1), ("r9", "G", "green", "first", 1),
    ("r10", "F", "older", "first", 1), ("r11", "H", "green", "first", 1),
)


def equal(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def unique_events(rows):
    by_id = {}
    for key, *record in rows:
        payload = tuple(record)
        if key in by_id and by_id[key] != payload:
            raise ValueError("event identity conflict")
        by_id[key] = payload
    return by_id


def aggregate(sub, rev):
    submits, reviews = unique_events(sub), unique_events(rev)
    eligible = [(card, version) for card, version in submits.values()
                if card in GROUP and version == VERSION]
    present = {card for card, _ in eligible}
    statuses, touched = {}, set()
    assessor_pairs, valid = set(), 0
    signs = defaultdict(set)
    for card, version, judge, verdict in reviews.values():
        if card in present and version == VERSION:
            if verdict not in (0, 1):
                raise ValueError("invalid verdict")
            valid += 1
            touched.add(card)
            signs[card].add(verdict)
            assessor_pairs.add((card, judge))
    for card in present:
        options = signs[card]
        statuses[card] = ("unread" if not options else "conflict" if len(options) > 1
                          else "pass" if 1 in options else "fail")
    counts = (len(sub), len(submits), len(eligible), len(present),
              len(rev), len(reviews), valid, len(touched), len(assessor_pairs),
              valid-len(assessor_pairs), valid-len(touched))
    return counts, statuses


def reference(sub, rev):
    unique_sub, unique_rev = set(sub), set(rev)
    if len({row[0] for row in unique_sub}) != len(unique_sub) or len(
            {row[0] for row in unique_rev}) != len(unique_rev):
        raise ValueError("event identity conflict")
    result, submit_count, review_count, pairs, touched = {}, 0, 0, 0, 0
    for card in GROUP:
        sends = [r for r in unique_sub if r[1:] == (card, VERSION)]
        if not sends:
            continue
        submit_count += len(sends)
        reads = [r for r in unique_rev if r[1:3] == (card, VERSION)]
        review_count += len(reads)
        pairs += len({r[3] for r in reads})
        touched += bool(reads)
        positive, negative = any(r[4] == 1 for r in reads), any(r[4] == 0 for r in reads)
        if any(r[4] not in (0, 1) for r in reads):
            raise ValueError("invalid verdict")
        result[card] = { (True, True): "conflict", (True, False): "pass",
                         (False, True): "fail", (False, False): "unread"}[positive, negative]
    return (len(sub), len(unique_sub), submit_count, len(result), len(rev), len(unique_rev),
            review_count, touched, pairs, review_count-pairs, review_count-touched), result


def group_totals(status):
    groups = {}
    for g in ("blue", "gold"):
        items = [v for k, v in status.items() if GROUP[k] == g]
        groups[g] = len(items), items.count("pass") + items.count("fail"), items.count("pass")
    return groups


def weighted_bounds(groups, weights):
    lo = sum(w*F(groups[g][2], groups[g][0]) for g, w in weights.items())
    hi = sum(w*F(groups[g][2] + groups[g][0] - groups[g][1], groups[g][0]) for g, w in weights.items())
    return lo, hi


def brute_bounds(status, weights):
    todo = [card for card, v in status.items() if v in ("conflict", "unread")]
    results = []
    for guesses in product((0, 1), repeat=len(todo)):
        imputed = dict(zip(todo, guesses))
        rates = {}
        for g in weights:
            cards = [key for key in status if GROUP[key] == g]
            rates[g] = F(sum(imputed[key] if key in imputed else status[key] == "pass"
                             for key in cards), len(cards))
        results.append(sum(w*rates[g] for g, w in weights.items()))
    return min(results), max(results)


want_counts = (10, 9, 7, 6, 12, 11, 9, 5, 8, 1, 4)
want = {"A": "pass", "B": "fail", "C": "conflict", "E": "pass", "F": "unread", "G": "pass"}
equal(aggregate(SUB, REV), (want_counts, want), "paper case")
cases = (
    (SUB, REV), (SUB[::-1], REV[::-1]), (SUB + SUB[:1], REV + REV[:1]),
    (SUB + (("s10", "A", VERSION),), REV),
    (SUB, REV + (("r12", "A", VERSION, "first", 1),)),
    (SUB, REV + (("r12", "A", VERSION, "second", 0),)),
)
for subs, revs in cases:
    equal(aggregate(subs, revs), reference(subs, revs), "event join versus roster scan")
equal(aggregate(*cases[3])[0][2:4], (8, 6), "resubmission changes events not answer count")
equal(aggregate(*cases[4])[0][-2], 2, "genuine same-grader regrade")
equal(aggregate(*cases[5])[1]["A"], "conflict", "conflict survives more positive events")
equal(group_totals(want), {"blue": (3, 2, 1), "gold": (3, 2, 2)}, "group denominators")
for weights, expected in (
    ({"blue": F(1, 2), "gold": F(1, 2)}, (F(1, 2), F(5, 6))),
    ({"blue": F(3, 4), "gold": F(1, 4)}, (F(5, 12), F(3, 4))),
):
    equal(weighted_bounds(group_totals(want), weights), expected, "weighted bounds")
    equal(brute_bounds(want, weights), expected, "enumerated bounds")
for routine in (aggregate, reference):
    try:
        routine(SUB + (("s1", "B", VERSION),), REV)
    except ValueError as error:
        equal(str(error), "event identity conflict", "contradictory event key")
    else:
        raise ValueError("a conflicting event key was accepted")
print("submissions rows/id/valid/forms: 10/9/7/6")
print("review rows/id/valid/touched/pairs/same-grader repeats/postfirst: 12/11/9/5/8/1/4")
print("eligibles/submitted/judged/passed: 8/6/4/3")
print("six independent ledger checks; weighted completion checks 1/2..5/6 and 5/12..3/4")
