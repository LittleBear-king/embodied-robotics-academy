"""Fictional library card counts; exact arithmetic, no external data."""
from collections import Counter
from fractions import Fraction as F

# group, score, cards, actually needs repair
ROWS = (("A", F(0), 36, 0), ("A", F(1, 4), 12, 3),
        ("A", F(1, 2), 8, 4), ("A", F(3, 4), 4, 3),
        ("B", F(0), 12, 0), ("B", F(1, 4), 16, 4),
        ("B", F(1, 2), 8, 4), ("B", F(3, 4), 4, 3))
COST = {"put": (0, 8), "pull": (4, 0), "review": (1, 1)}
S = (F(0), F(1, 4), F(1, 2), F(3, 4))
N = sum(row[2] for row in ROWS)


def ensure(condition, message):
    if not condition:
        raise RuntimeError(message)


def threshold(s, low, high):
    if s < low:
        return "put"
    if s >= high:
        return "pull"
    return "review"


def aggregate_plan(plan):
    costs = Counter()
    reviews = Counter()
    for group, score, n, pos in ROWS:
        action = plan(group, score)
        c0, c1 = COST[action]
        costs[group] += (n - pos) * c0 + pos * c1
        reviews[group] += n if action == "review" else 0
    return tuple(costs[g] for g in "AB"), tuple(reviews[g] for g in "AB")


CARDS = tuple((g, s, y) for g, s, n, pos in ROWS
              for y in (0, 1) for _ in range((n-pos, pos)[y]))


def card_plan(plan):
    trace = [(g, plan(g, s), y) for g, s, y in CARDS]
    # Intentionally not COST table; inspect each event.
    return (
        tuple(sum(8 for g1, a, y in trace if g1 == g and a == "put" and y)
              + sum(4 for g1, a, y in trace if g1 == g and a == "pull" and not y)
              + sum(1 for g1, a, _ in trace if g1 == g and a == "review")
              for g in "AB"),
        tuple(sum(g1 == g and a == "review" for g1, a, _ in trace)
              for g in "AB"),
    )


def score_cards(score_fn):
    pairs = [(score_fn(s), y) for _, s, y in CARDS]
    correct = sum((s >= F(1, 2)) == bool(y) for s, y in pairs)
    brier = sum((s - y) ** 2 for s, y in pairs) / N
    pos = [s for s, y in pairs if y]
    neg = [s for s, y in pairs if not y]
    wins = sum((1 if u > v else F(1, 2) if u == v else 0)
               for u in pos for v in neg)
    return correct, brier, wins / (len(pos) * len(neg))


def main():
    ranges = (*S, F(1))
    policies = [(l, h) for l in ranges for h in ranges if l <= h]
    checked = 0
    for la, ha in policies:
        for lb, hb in policies:
            plan = lambda g, s: threshold(s, *((la, ha) if g == "A" else (lb, hb)))
            ensure(aggregate_plan(plan) == card_plan(plan), "aggregate/card mismatch")
            checked += 1
    exact = score_cards(lambda s: s)
    shrink = score_cards(lambda s: s / 2)
    default = score_cards(lambda s: F(0))
    ensure(exact == (83, F(43, 400), F(37, 42)), "exact score witness")
    ensure(shrink[0] == default[0] == 79, "imbalance witness")
    ensure(shrink[2] == exact[2] and shrink[1] > exact[1], "AUC invariance")
    unconstrained = aggregate_plan(lambda g, s: threshold(s, F(1, 8), F(3, 4)))
    no_review = aggregate_plan(lambda g, s: threshold(s, F(1, 3), F(1, 3)))
    global_budget = sorted(
        (sum(c), l, h, c, r) for l, h in policies
        for c, r in [aggregate_plan(lambda g, s: threshold(s, l, h))]
        if sum(r) <= 24)
    group_budget = sorted(
        (sum(c), max(F(c[0], 60), F(c[1], 40)), la, ha, lb, hb, c, r)
        for la, ha in policies for lb, hb in policies
        for c, r in [aggregate_plan(
            lambda g, s: threshold(s, *((la, ha) if g == "A" else (lb, hb))))]
        if sum(r) <= 24)
    ensure(unconstrained == ((24, 28), (20, 24)), "unlimited workload witness")
    ensure(no_review == ((44, 52), (0, 0)), "zero workload witness")
    ensure(global_budget[0][0] == 80, "global cap optimum witness")
    ensure(group_budget[0][0] == 72, "group cap optimum witness")
    ensure(aggregate_plan(lambda g, s: "review")[1] == (60, 40), "coverage witness")
    ensure(threshold(F(3, 4), F(1, 8), F(3, 4)) == "pull", "equality witness")
    print("enumerated cross-group interval policies:", checked)
    print("correct, Brier, AUC:", exact, shrink, default)
    print("unlimited and no-review group costs/reviews:", unconstrained, no_review)
    print("shared cap and separate policy best:", global_budget[0], group_budget[0])


if __name__ == "__main__":
    main()
