from collections import Counter
from itertools import product

COLORS = "RB"
PAIRS = ("RR", "RB", "BR", "BB")
A = "RRRRBBBBRB"
B = "RRRBBBRRBB"


def check(word):
    if not word or any(c not in COLORS for c in word):
        raise ValueError("invalid paper word")


def summary(word):
    check(word)
    counts = Counter(word)
    pairs = Counter(a + b for a, b in zip(word, word[1:]))
    return tuple(counts[x] for x in COLORS), tuple(pairs[pair] for pair in PAIRS)


def longest(word, color):
    peak = streak = 0
    for item in word:
        streak = streak + 1 if item == color else 0
        peak = max(peak, streak)
    return peak


def window_max(word, width):
    check(word)
    if type(width) is not int or not 1 <= width <= len(word):
        raise ValueError("invalid window")
    peak = running = sum(c == "R" for c in word[:width])
    for old, new in zip(word, word[width:]):
        running += (new == "R") - (old == "R")
        peak = max(peak, running)
    return peak


def direct_pairs(word):
    indices = range(len(word) - 1)
    return tuple(sum(word[i:i+2] == key for i in indices) for key in PAIRS)


def direct_windows(word, width):
    return max(word[i:i+width].count("R") for i in range(len(word) - width + 1))


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual!r} != {expected!r}")


signature = ((5, 5), (3, 2, 1, 3))
require(summary(A), signature, "witness A")
require(summary(B), signature, "witness B")
require((longest(A, "R"), longest(B, "R")), (4, 3), "run witness")
require((window_max(A, 4), window_max(B, 4)), (4, 3), "window witness")
require(window_max("BBRRRR", 4), 4, "last window")
independent = tuple(a + b for a, b in zip(summary("RR")[1], summary("BB")[1]))
require(independent, (1, 0, 0, 1), "independent sections")
require(summary("RRBB")[1], (1, 1, 0, 1), "joined word")

closed_class = [f'{"R"*r}{"B"*b}{"R"*(5-r)}{"B"*(5-b)}'
                for r, b in product(range(1, 5), repeat=2)]
filtered = {"".join(chars) for chars in product(COLORS, repeat=10)
            if summary("".join(chars)) == signature}
require(filtered, set(closed_class), "exact signature class")
distribution = Counter(window_max(word, 4) for word in filtered)
require(distribution, {3: 8, 4: 8}, "window distribution")

tested = window_tests = 0
for n in range(1, 9):
    for chars in product(COLORS, repeat=n):
        word = "".join(chars)
        counts, pairs = summary(word)
        require(counts, tuple(word.count(c) for c in COLORS), "color counts")
        require(pairs, direct_pairs(word), "pair oracle")
        require(sum(pairs), n - 1, "edge total")
        require(pairs[1] - pairs[2], (word[0] == "R") - (word[-1] == "R"), "boundaries")
        for c, self_index, entry_index in (("R", 0, 2), ("B", 3, 1)):
            require(word.count(c) - pairs[self_index],
                    (word[0] == c) + pairs[entry_index], "run count")
            oracle = max((width for width in range(n + 1) if c * width in word))
            require(longest(word, c), oracle, "run oracle")
        for width in range(1, n + 1):
            require(window_max(word, width), direct_windows(word, width), "width oracle")
            require(window_max(word[::-1], width), window_max(word, width), "reversal")
            window_tests += 1
        tested += 1

bad = [lambda: summary(""), lambda: summary("RX"),
       lambda: window_max("RR", 0), lambda: window_max("R", 2)]
for probe in bad:
    try:
        probe()
    except ValueError:
        continue
    raise RuntimeError("invalid sample accepted")

print("shared_counts", *signature[0], "shared_pairs", *signature[1])
print("A run_R", longest(A, "R"), "window4", window_max(A, 4))
print("B run_R", longest(B, "R"), "window4", window_max(B, 4))
print(f"same_signature={len(filtered)} max3={distribution[3]} max4={distribution[4]}")
print("segmented", *independent, "joined", *summary("RRBB")[1])
print(f"words={tested} widths={window_tests} invalid={len(bad)}")
