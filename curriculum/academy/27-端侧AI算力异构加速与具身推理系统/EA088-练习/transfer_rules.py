"""Audit an invented, finite catalogue. No inputs outside this file."""

from itertools import combinations, product


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def derive(labels, answers):
    if not labels or len(labels) != len(answers):
        raise ValueError("need equally sized, nonempty columns")
    if any(type(answer) is not bool for answer in answers):
        raise ValueError("answers must be explicit bool values")
    first = {}
    for i, (label, answer) in enumerate(zip(labels, answers)):
        if label not in first:
            first[label] = i
        elif answers[first[label]] != answer:
            return None, (first[label], i)
    return {label: answers[i] for label, i in first.items()}, None


def review(labels, answers):
    rule, witness = derive(labels, answers)
    has_conflict = any(
        labels[i] == labels[j] and answers[i] != answers[j]
        for i, j in combinations(range(len(labels)), 2)
    )
    check((rule is None) == has_conflict, ("pair oracle", labels, answers))
    if has_conflict:
        i, j = witness
        check(0 <= i < j < len(labels), "invalid witness indices")
        check(labels[i] == labels[j] and answers[i] != answers[j], "invalid witness")
    else:
        check(witness is None and set(rule) == set(labels), "invalid coverage")
        check(tuple(rule[label] for label in labels) == answers, "invalid round trip")
    return rule, witness


def main():
    detailed = ("A", "B", "A", "C", "D", "C")
    brief = ("red", "red", "red", "blue", "blue", "blue")
    ring = (True, False, True, True, False, True)
    deep = (False, False, False, True, True, True)
    check(review(detailed, ring) == ({"A": True, "B": False, "C": True, "D": False}, None), "manual fine ring")
    check(review(brief, ring) == (None, (0, 1)), "manual brief ring")
    print("six cards: ring fine=covered brief=conflict")
    check(review(brief, deep) == ({"red": False, "blue": True}, None), "manual deep")
    print("six cards: deep red=false blue=true vacant=uncovered")
    rejected = 0
    for labels, answers in (((), ()), ((0, 1), (True,)), ((0,), (1,))):
        try:
            derive(labels, answers)
        except ValueError:
            rejected += 1
        else:
            raise RuntimeError("invalid columns accepted")
    print(f"invalid input cases rejected: {rejected}")
    matrices = merges = 0
    for labels in product(range(3), repeat=4):
        for answers in product((False, True), repeat=4):
            fine_ok = review(labels, answers)[0] is not None
            matrices += 1
            for coarsen in product(range(2), repeat=3):
                coarse = tuple(coarsen[label] for label in labels)
                coarse_ok = review(coarse, answers)[0] is not None
                check(fine_ok or not coarse_ok, ("information increased", labels, answers, coarse))
                merges += 1
    check((matrices, merges) == (1296, 10368), "incomplete matrix")
    print(f"four cards: matrices={matrices} merge_checks={merges}")


if __name__ == "__main__":
    main()
