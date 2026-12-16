from fractions import Fraction as F
from itertools import product

MASKS = ((False, False), (True, False), (False, True), (True, True))
CARDS = {"ordinary": (F(0), F(3, 5), F(-2, 5)),
         "cancel": (F(0), F(3, 5), F(-3, 5)),
         "half": (F(0), F(1, 2), F(1, 2))}


def need(test, label):
    if not test:
        raise ValueError(label)


def run(card, mask):
    need(len(mask) == 2 and all(type(m) is bool for m in mask), "invalid mask")
    x, d1, d2 = card
    a = x+d1
    y = a if mask[0] else F(round(a))
    b = y+d2
    z = b if mask[1] else F(round(b))
    bill = (2, 2*sum(mask), int(mask[0] != mask[1]))
    return y, z, bill


def grid(v):
    return F(min(range(-8, 9), key=lambda i: (abs(v-i), i % 2)))


def straight(card, mask):
    x, d1, d2 = card
    a = x+d1
    if not mask[0]:
        a = grid(a)
    b = a+d2
    if not mask[1]:
        b = grid(b)
    return a, b


def main():
    expected = {
        "ordinary": (F(1), F(0), F(3, 5), F(1, 5)),
        "cancel": (F(0), F(0), F(2, 5), F(0)),
        "half": (F(0), F(1), F(1, 2), F(1)),
    }
    for name, card in CARDS.items():
        score = []
        for mask, zref, cost in zip(MASKS, expected[name], (2, 5, 5, 6)):
            y, z, bill = run(card, mask)
            need(z == zref and sum(bill) == cost, "hand ledger")
            need((y, z) == straight(card, mask), "independent grid")
            score.append(str(z))
        print(name, *score)
    for card in product(tuple(F(i, 4) for i in range(-4, 5)), repeat=3):
        x, d1, d2 = card
        for mask in MASKS:
            y, z, bill = run(card, mask)
            need((y, z) == straight(card, mask), "grid mismatch")
            need(z-(x+d1+d2) == (y-(x+d1))+(z-(y+d2)), "bad residual")
            need(abs(z-(x+d1+d2)) <= F(2-sum(mask), 2), "bound")
    try:
        run(CARDS["ordinary"], (True, 0))
    except ValueError as exc:
        need(str(exc) == "invalid mask", "wrong reason")
    else:
        raise ValueError("invalid mask accepted")
    need(run(CARDS["ordinary"], (True, False))[1] != run(CARDS["ordinary"], (False, True))[1], "stage order")
    need(abs(run(CARDS["cancel"], (False, True))[1]) > abs(run(CARDS["cancel"], (False, False))[1]), "cancellation")
    print("costs 2 5 5 6")
    print("729 triples, 2916 masks, 12 hand rows, 3 controls")


if __name__ == "__main__":
    main()
