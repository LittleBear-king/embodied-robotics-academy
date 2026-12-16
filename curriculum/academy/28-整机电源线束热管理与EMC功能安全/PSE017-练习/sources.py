"""Fictional museum impression counts. No physical data or model."""
import itertools
import json

DOMAIN = range(4)


def enumerate_worlds(total, first, difference):
    return {
        (a, b, c)
        for a, b, c in itertools.product(DOMAIN, repeat=3)
        if a + b + c == total
        and (first is None or a == first)
        and (difference is None or b - c == difference)
    }


def eliminate(total, first, difference):
    worlds = set()
    for a in DOMAIN if first is None else (first,):
        remaining = total - a
        if difference is not None:
            doubled_b = remaining + difference
            scan = () if doubled_b % 2 else (doubled_b // 2,)
        else:
            scan = range(max(0, remaining - 3), min(3, remaining) + 1)
        for b in scan:
            c = remaining - b
            if a in DOMAIN and b in DOMAIN and c in DOMAIN:
                worlds.add((a, b, c))
    return worlds


def main():
    examples = (
        ("summary_only", 4, None, None, 12),
        ("first_exact", 4, 2, None, 3),
        ("unique", 4, 2, 0, 1),
        ("parity_conflict", 4, 2, 1, 0),
        ("outside_domain", 4, 2, 4, 0),
        ("zero_total", 0, None, None, 1),
        ("extreme", 9, None, None, 1),
    )
    answers = {}
    for tag, total, first, diff, expected in examples:
        a = enumerate_worlds(total, first, diff)
        b = eliminate(total, first, diff)
        if a != b or len(a) != expected:
            raise RuntimeError(tag)
        answers[tag] = sorted(a)
    count = 0
    for total, first, diff in itertools.product(
            range(10), (None, 0, 1, 2, 3), (None, *range(-4, 5))):
        if enumerate_worlds(total, first, diff) != eliminate(total, first, diff):
            raise RuntimeError((total, first, diff))
        count += 1
    print(json.dumps({"examples": answers, "finite_crosscheck": count}, sort_keys=True))


if __name__ == "__main__":
    main()
