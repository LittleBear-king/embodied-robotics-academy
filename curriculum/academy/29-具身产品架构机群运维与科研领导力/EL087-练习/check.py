from itertools import combinations

CARDS = {"A": {1, 2, 3}, "B": {1, 2, 4}, "C": {4, 5}}
COST = {"A": 3, "B": 2, "C": 2}

def score(group):
    if len(group) != len(set(group)):
        raise ValueError("duplicate component")
    target = set().union(*(CARDS[k] for k in group))
    return len(target), sum(COST[k] for k in group)

expected = {"": (0, 0), "A": (3, 3), "B": (3, 2), "C": (2, 2),
            "AB": (4, 5), "AC": (5, 5), "BC": (4, 4), "ABC": (5, 7)}
actual = {"".join(g): score(g) for n in range(4) for g in combinations(CARDS, n)}
if actual != expected:
    raise RuntimeError((actual, expected))
for key, value in actual.items():
    print(key or "-", *value)
drops = tuple(actual["ABC"][0] - actual["".join(x for x in CARDS if x != k)][0]
              for k in CARDS)
if drops != (1, 0, 1) or actual["B"][0] == 0:
    raise RuntimeError(drops)
print("leave-one-out", drops)
orders = {"ABC": (3, 1, 1), "CBA": (2, 2, 1), "ACB": (3, 2, 0)}
for order, want in orders.items():
    got = tuple(score(order[:i+1])[0] - score(order[:i])[0] for i in range(3))
    if got != want:
        raise RuntimeError((order, got, want))
    print(order, got)
try:
    score("AA")
except ValueError:
    print("duplicate rejected")
else:
    raise RuntimeError("invalid configuration accepted")
