"""Exact synthetic finite search and independent grid; no design or any real performance/constraints."""
from fractions import Fraction as F

GRID = tuple(map(F, range(13)))
LIPSCHITZ = F(1, 3)
MARGIN = F(-1, 10)
BUDGET = 6


def oracle(x):
    return (x - 9) ** 2 / 4 + 3, abs(x - 6) / 3 - 1


def upper(x, rows, bound):
    if bound is None or not rows or bound < 0:
        return None
    return min(y[1] + bound * abs(x - t) for t, y in rows.items())


def interpolate(x, rows):
    left, right = max(t for t in rows if t <= x), min(t for t in rows if t >= x)
    if left == right:
        return rows[left][0]
    return rows[left][0] + (rows[right][0] - rows[left][0]) * (x - left) / (right - left)


def search():
    ledger = {x: oracle(x) for x in (F(0), F(6), F(12))}  # Paper seeds may be outside the filter.
    history = []
    while len(ledger) < BUDGET:
        possible = [x for x in GRID if x not in ledger and upper(x, ledger, LIPSCHITZ) <= MARGIN]
        if not possible:
            break
        x = min(possible, key=lambda t: (interpolate(t, ledger), -t))
        claim = upper(x, ledger, LIPSCHITZ)
        ledger[x] = oracle(x)
        history.append((x, claim, ledger[x]))
    winner = min((x for x, row in ledger.items() if row[1] <= MARGIN), key=lambda x: (ledger[x][0], x))
    return winner, ledger, history


def verify():
    winner, ledger, history = search()
    assert len(ledger) == BUDGET and tuple(x for x, _, _ in history) == (8, 7, 5)
    assert all(exact[1] <= claim <= MARGIN for _, claim, exact in history)
    # Analytic independent proof: abs(x-6) <= 27/10 and cost improves up through 9.
    cap = F(87, 10)
    assert cap < 9 and int(cap) == winner == 8
    held = tuple(F(n, 2) for n in range(1, 24, 2))
    assert set(held).isdisjoint(ledger)
    eligible = sorted(x for x in held if F(33, 10) <= x <= cap)
    assert eligible[-1] == F(17, 2)
    assert all(oracle(x)[1] <= MARGIN for x in eligible)
    assert oracle(eligible[-1])[0] < ledger[winner][0]
    assert upper(F(8), ledger, None) is None
    print("PASS: budget 6 including seeds; selected 8/7/5; independent holdout 8.5 improves discrete winner 8")
    print("Synthetic points only. No real probability, designs, qualification, test or operation.")


if __name__ == "__main__":
    verify()
