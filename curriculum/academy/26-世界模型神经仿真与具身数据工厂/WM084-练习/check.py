"""Exact finite classroom counterexample: no live data, no device."""
from fractions import Fraction as F
from itertools import product

STATES = (0, 1)
ACTIONS = ("blue", "gold")
TRUE = {"blue": F(3, 4), "gold": F(1, 4)}
SWAP = {"blue": F(1, 4), "gold": F(3, 4)}
MIX = dict.fromkeys(ACTIONS, F(1, 2))


def check(condition, tag):
    if not condition:
        raise RuntimeError(tag)


def trans(kernel, s, a, next_state):
    stay = kernel[a]
    return stay if s == next_state else 1 - stay


def enumerate_cards(kernel, start, cards):
    """All visible paths, including those which leave and return."""
    end = [F(0), F(0)]
    no_flip = F(0)
    for path in product(STATES, repeat=len(cards)):
        p = F(1)
        old = start
        for a, new in zip(cards, path):
            p *= trans(kernel, old, a, new)
            old = new
        end[old] += p
        if all(s == start for s in path):
            no_flip += p
    return tuple(end), no_flip


def parity_cards(kernel, start, cards):
    """Independent compressed solution, no transition routine or path list."""
    correlation, no_flip = F(1), F(1)
    for a in cards:
        correlation *= 2 * kernel[a] - 1
        no_flip *= kernel[a]
    same = (1 + correlation) / 2
    return ((same, 1 - same) if start == 0 else (1 - same, same)), no_flip


def plan(kernel, horizon):
    """Backward recursion; entry i holds the rule with i+1 steps to go."""
    values, rules = (F(0), F(1)), []
    for _ in range(horizon):
        q = {
            s: {a: sum(trans(kernel, s, a, n) * values[n] for n in STATES)
                for a in ACTIONS} for s in STATES
        }
        rule = {s: max(ACTIONS, key=q[s].__getitem__) for s in STATES}
        rules.append(rule)
        values = tuple(q[s][rule[s]] for s in STATES)
    return values, rules


def evaluate(kernel, start, rules):
    """Execute a frozen policy only in the paper reference kernel."""
    value = F(0)
    for path in product(STATES, repeat=len(rules)):
        p, s = F(1), start
        for new, rule in zip(path, reversed(rules)):
            p *= trans(kernel, s, rule[s], new)
            s = new
        value += p * s
    return value


def score(candidate):
    expected = F(0)
    for state, card in product(STATES, ACTIONS):
        q, p = trans(candidate, state, card, 1), trans(TRUE, state, card, 1)
        expected += (p * (1 - q)**2 + (1 - p) * q**2) / 4
    return expected


def main():
    comparisons = 0
    for n in range(8):
        for cards in product(ACTIONS, repeat=n):
            for kernel in (TRUE, SWAP, MIX):
                for start in STATES:
                    path, algebra = enumerate_cards(kernel, start, cards), parity_cards(kernel, start, cards)
                    check(path == algebra and sum(path[0]) == 1, "independent decomposition")
                    comparisons += 1
    for card in ACTIONS:
        for kernel in (TRUE, SWAP, MIX):
            check(sum(trans(kernel, s, card, 1) / 2 for s in STATES) == F(1, 2), "marginal")
        for start in STATES:
            check(sum(trans(TRUE, start, a, 1) / 2 for a in ACTIONS) == F(1, 2), "masked")
            check(trans(TRUE, start, card, 1) != trans(SWAP, start, card, 1), "cell detects swap")
    true_two, swap_two = enumerate_cards(TRUE, 1, ("blue", "blue")), enumerate_cards(SWAP, 1, ("blue", "blue"))
    check(true_two[0][1] == swap_two[0][1] == F(5, 8), "endpoint cancellation")
    check((true_two[1], swap_two[1]) == (F(9, 16), F(1, 16)), "event detects swap")
    check([score(k) for k in (TRUE, SWAP, MIX)] == [F(3, 16), F(7, 16), F(1, 4)], "proper score")
    for horizon in range(1, 8):
        truth_values, truth_policy = plan(TRUE, horizon)
        swap_values, swap_policy = plan(SWAP, horizon)
        for s in STATES:
            check(truth_values[s] == evaluate(TRUE, s, truth_policy) == F(3, 4), "true policy")
            check(swap_values[s] == evaluate(SWAP, s, swap_policy) == F(3, 4), "self report")
            check(evaluate(TRUE, s, swap_policy) == F(1, 4), "reference regret")
    print("enumeration vs parity comparisons:", comparisons)
    print("conditional Brier true swap masked:", *[score(k) for k in (TRUE, SWAP, MIX)])
    print("same endpoint; no flip true swap:", true_two[0][1], true_two[1], swap_two[1])
    print("reference value true swap; regret:", F(3, 4), F(1, 4), F(1, 2))


if __name__ == "__main__":
    main()
