"""Purely fictional symbol ordering; no geometry, hardware, or network."""
from itertools import permutations


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def ranks(reference, observed):
    require(len(reference) == len(set(reference)), "duplicate-reference")
    require(len(observed) == len(set(observed)), "duplicate-observed")
    require(set(reference) == set(observed), "different-labels")
    positions = {label: i for i, label in enumerate(reference)}
    return tuple(positions[label] for label in observed)


def direct(data):
    return sum(a > b for i, a in enumerate(data) for b in data[i+1:])


def merge_count(data):
    if len(data) < 2:
        return list(data), 0
    mid = len(data) // 2
    left, a = merge_count(data[:mid])
    right, b = merge_count(data[mid:])
    i, j, total = 0, 0, a+b
    out = []
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            out.append(left[i])
            i += 1
        else:
            out.append(right[j])
            total += len(left) - i
            j += 1
    return out + left[i:] + right[j:], total


def test():
    count = 0
    for size in range(8):
        ref = tuple(range(size))
        for labels in permutations(ref):
            sequence = ranks(ref, labels)
            ordered, found = merge_count(sequence)
            require(found == direct(sequence) and ordered == list(ref), "disagreement")
            count += 1
    require(direct(ranks("ABCD", "CBDA")) == 4, "paper-example")
    require(direct(ranks("ABCD", "DCBA")) == 6, "paper-reverse")
    require(direct(ranks("ABCD", "ABCD")) == 0, "paper-match")
    for a, b, reason in (("AAC", "ABC", "duplicate-reference"),
                         ("ABC", "AAC", "duplicate-observed"),
                         ("ABC", "ABX", "different-labels")):
        try:
            ranks(a, b)
        except ValueError as exc:
            require(str(exc) == reason, "wrong-reason")
        else:
            raise RuntimeError("invalid school labels")
    print(f"fictional label lists: {count}; worked examples: 3; negative inputs: 3")


if __name__ == "__main__":
    test()
