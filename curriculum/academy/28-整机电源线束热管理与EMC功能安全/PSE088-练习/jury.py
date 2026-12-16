from itertools import permutations, product


def require(ok, message):
    if not ok:
        raise ValueError(message)


def graph(n, votes):
    require(type(n) is int and n >= 1, "roster")
    require(len(votes) > 0, "empty profiles excluded by contract")
    roster = set(range(n))
    require(all(len(v) == n and set(v) == roster for v in votes), "ranking")
    tally = [[0] * n for _ in range(n)]
    for ballot in votes:
        for i, a in enumerate(ballot):
            for b in ballot[i + 1:]:
                tally[a][b] += 1
    return [[tally[a][b] if tally[a][b] > tally[b][a] else 0
             for b in range(n)] for a in range(n)]


def floyd(n, votes):
    w = graph(n, votes)
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if i != j:
                    w[i][j] = max(w[i][j], min(w[i][k], w[k][j]))
    return tuple(map(tuple, w))


def reach(n, votes):
    w = graph(n, votes)
    out = [[0] * n for _ in range(n)]
    for t in {x for row in w for x in row if x > 0}:
        for i in range(n):
            seen, pending = {i}, [i]
            while pending:
                a = pending.pop()
                for b, strength in enumerate(w[a]):
                    if strength >= t and b not in seen:
                        seen.add(b)
                        pending.append(b)
            for j in seen - {i}:
                out[i][j] = max(out[i][j], t)
    return tuple(map(tuple, out))


def main():
    cycle = ((0, 1, 2), (1, 2, 0), (2, 0, 1))
    chain = ((0, 1, 2), (0, 1, 2), (2, 1, 0))
    tie = ((0, 1), (1, 0))
    asymmetric = ((0, 1, 2),) * 3 + ((1, 2, 0),) * 2 + ((2, 0, 1),) * 2
    examples = (
        (3, cycle, ((0, 2, 2), (2, 0, 2), (2, 2, 0))),
        (3, chain, ((0, 2, 2), (0, 0, 2), (0, 0, 0))),
        (2, tie, ((0, 0), (0, 0))),
        (1, ((0,),), ((0,),)),
        (3, asymmetric, ((0, 5, 5), (4, 0, 5), (4, 4, 0))),
    )
    for n, votes, expected in examples:
        require(floyd(n, votes) == reach(n, votes) == expected, "worked")
    count = 0
    for n, max_voters in ((1, 3), (2, 5), (3, 5), (4, 3)):
        orderings = list(permutations(range(n)))
        for m in range(1, max_voters + 1):
            for votes in product(orderings, repeat=m):
                require(floyd(n, votes) == reach(n, votes), "disagreement")
                count += 1
    for method in (floyd, reach):
        for n, votes in ((0, ((0,),)), (2, ()), (2, ((0, 0),))):
            try:
                method(n, votes)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid input accepted")
    print(f"worked={len(examples)} finite_cases={count} negatives=6 exact=1")


if __name__ == "__main__":
    main()
