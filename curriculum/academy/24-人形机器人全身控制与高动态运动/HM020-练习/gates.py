from itertools import product

BASE = (1, 4, 2, 3)
NAMES = ("A", "B", "C", "D")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def review(names, counts):
    if (names != NAMES or len(counts) != 4
            or any(type(c) is not int or not 0 <= c <= 6 for c in counts)):
        return "structure"
    if sum(counts) != 10:
        return "sum"
    if sum(i*c for i,c in enumerate(counts,1)) != 27:
        return "weighted"
    if counts != BASE:
        return "exact"
    return "ok"


def main():
    accepted = []
    coarse = []
    for p in product(range(7), repeat=4):
        result = review(NAMES, p)
        if result in ("ok","exact"):
            coarse.append(p)
        if result == "ok":
            accepted.append(p)
    # Independent elimination: choose only the two trailing cells, solve front.
    predicted = []
    for c,d in product(range(7), repeat=2):
        b = 17-2*c-3*d
        a = 10-b-c-d
        if 0 <= a <= 6 and 0 <= b <= 6:
            predicted.append((a,b,c,d))
    need(sorted(coarse) == sorted(predicted) and len(coarse) == 14, "coarse oracle")
    need(accepted == [BASE], "only exact tuple")
    controls = [
        (("B","A","C","D"),BASE,"structure"),
        (NAMES,(True,4,2,3),"structure"),
        (NAMES,(1,4,2,2),"sum"),
        (NAMES,(4,1,2,3),"weighted"),
        (NAMES,(2,2,3,3),"exact"),
        (NAMES,BASE,"ok"),
    ]
    for names, counts, expected in controls:
        need(review(names,counts) == expected, "fault localization")
    print("full catalogue:", 7**4)
    print("two aggregate survivors:", len(coarse))
    print("exact survivors:", len(accepted))
    print("independent elimination, order, type, collision: OK")


if __name__ == "__main__":
    main()
