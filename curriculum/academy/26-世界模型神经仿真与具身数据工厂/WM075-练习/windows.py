"""Fictional booklet windows, with integer page numbers and no I/O."""
from itertools import product


SPLIT = {"book-A": "learn", "book-B": "check"}
N = 6


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify_input(rows, k, h, cutoff):
    need(type(k) is type(h) is type(cutoff) is int and
         1 <= k <= N and 1 <= h <= N and 0 <= cutoff < N, "bad policy")
    seen = set()
    for book, page, value in rows:
        need(book in SPLIT and type(page) is int and 0 <= page < N, "bad key")
        need(type(value) is int and value in (0, 1), "bad card")
        need((book, page) not in seen, "duplicate card")
        seen.add((book, page))


def by_index(rows, k, h, cutoff):
    verify_input(rows, k, h, cutoff)
    pages = {(book, p): value for book, p, value in rows}
    prediction, supervised = [], []
    for book, split in sorted(SPLIT.items()):
        for t in range(k - 1, cutoff + 1):
            context = [(book, i) for i in range(t - k + 1, t + 1)]
            if not all(p in pages for p in context):
                continue
            item = (book, split, t, tuple(pages[p] for p in context), t + h)
            prediction.append(item)
            later = [(book, i) for i in range(t + 1, t + h + 1)]
            if t + h <= cutoff and all(p in pages for p in later):
                supervised.append((*item, pages[later[-1]]))
    return prediction, supervised


def by_runs(rows, k, h, cutoff):
    verify_input(rows, k, h, cutoff)
    prediction, supervised = [], []
    for book in sorted(SPLIT):
        chunk_start, end, chunk = None, None, []
        for page, value in sorted((p, v) for b, p, v in rows
                                  if b == book and p <= cutoff):
            if end is None or page != end + 1:
                chunk_start, chunk = page, []
            end = page
            chunk.append(value)
            if len(chunk) >= k:
                prediction.append((book, SPLIT[book], page, tuple(chunk[-k:]), page + h))
            if len(chunk) >= k + h:
                anchor = chunk_start + len(chunk) - h - 1
                supervised.append((book, SPLIT[book], anchor,
                                   tuple(chunk[-k-h:-h]), page, value))
    return prediction, supervised


def reject(rows, policy, expected):
    for call in (by_index, by_runs):
        try:
            call(rows, *policy)
        except ValueError as e:
            need(str(e) == expected, "wrong diagnostic")
        else:
            raise RuntimeError("invalid input accepted")


def main():
    simple = [("book-A", p, p % 2) for p in (0, 1, 2, 4, 5)]
    expected_pred = [
        ("book-A", "learn", 1, (0, 1), 3),
        ("book-A", "learn", 2, (1, 0), 4),
        ("book-A", "learn", 5, (0, 1), 7),
    ]
    for fn in (by_index, by_runs):
        need(fn(simple, 2, 2, 5) == (expected_pred, []), "crossed hole")
        expected_supervised = [("book-A", "learn", 1, (0, 1), 2, 0)]
        need(fn(simple, 2, 1, 2) == ([("book-A", "learn", 1, (0, 1), 2),
            ("book-A", "learn", 2, (1, 0), 3)], expected_supervised), "cutoff")
        need(fn(simple, 2, 1, 2) == fn(simple[:3], 2, 1, 2), "future row used")
        check = simple + [("book-B", 1, 1), ("book-B", 2, 0)]
        need(fn(check, 2, 2, 5)[0][-1] ==
             ("book-B", "check", 2, (1, 0), 4), "parent split")
    reject(simple + simple[:1], (2, 2, 5), "duplicate card")
    reject(simple + [("book-B", True, 0)], (2, 2, 5), "bad key")
    reject(simple + [("book-B", 0, 2)], (2, 2, 5), "bad card")
    reject(simple, (0, 2, 5), "bad policy")
    reject(simple, (2, 0, 5), "bad policy")
    reject(simple, (2, 2, 6), "bad policy")
    count = 0
    for flags in product((False, True), repeat=N * 2):
        rows = [(b, p, (j + p) % 2) for j, b in enumerate(SPLIT) for p in range(N)
                if flags[j * N + p]]
        for k, h, cutoff in product((1, 2, 3), (1, 2), (0, 2, 5)):
            need(by_index(rows, k, h, cutoff) == by_runs(rows[::-1], k, h, cutoff),
                 "window implementations disagree")
            count += 1
    print("finite_cases", count)
    print("negative_controls", 6)
    print("synthetic_gap_prediction_count", len(expected_pred))
    print("synthetic_gap_supervised_count", 0)


if __name__ == "__main__":
    main()
