"""Static modulo-seven paper ledger, with three independent representations."""
from itertools import product

COEFF = {"P": (1, 1), "Q": (2, 0), "Z": (0, 0)}
TABLE = {"P": (1, 2, 3, 4, 5, 6, 0), "Q": (0, 2, 4, 6, 1, 3, 5),
         "Z": (0, 0, 0, 0, 0, 0, 0)}


def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def trace(word, seed):
    if type(seed) is not int or not 0 <= seed < 7:
        raise ValueError("invalid initial state")
    pages = [seed]
    for letter in word:
        if letter == "P":
            seed = (seed + 1) % 7
        elif letter == "Q":
            seed = (2 * seed) % 7
        elif letter == "Z":
            seed = 0
        else:
            raise ValueError("invalid paper symbol")
        pages.append(seed)
    return pages


def affine_pages(word, seed):
    a, b = 1, 0
    pages = [seed]
    for letter in word:
        c, d = COEFF[letter]
        a, b = c*a % 7, (c*b+d) % 7
        pages.append((a*seed+b) % 7)
    return pages


def lookup(word):
    whole = tuple(range(7))
    for letter in word:
        whole = tuple(TABLE[letter][prev] for prev in whole)
    return whole


def recovered(word, seed, k):
    if type(k) is not int or not 0 <= k <= len(word):
        raise ValueError("invalid seam")
    prefix = trace(word[:k], seed)
    return prefix + trace(word[k:], prefix[-1])[1:]


def rejected(f, reason):
    try:
        f()
    except ValueError as exc:
        need(str(exc) == reason, "unexpected rejection")
    else:
        raise RuntimeError(f"missing rejection: {reason}")


def main():
    counts = [0, 0, 0]
    for n in range(6):
        for letters in product("PQZ", repeat=n):
            word = "".join(letters)
            counts[0] += 1
            terminal = lookup(word)
            for seed in range(7):
                pages = trace(word, seed)
                need(pages == affine_pages(word, seed), f"prefix mismatch {word} {seed}")
                need(pages[-1] == terminal[seed], f"lookup mismatch {word} {seed}")
                counts[1] += 1
                for k in range(n+1):
                    need(recovered(word, seed, k) == pages, f"seam mismatch {word} {seed} {k}")
                    counts[2] += 1
    need(counts == [364, 2548, 14035], "coverage counts")
    w, s = "PQP", 2
    first = trace(w, s)
    need(first == [2, 3, 6, 0] and trace(w, s) == first, "restart case")
    chained = trace(w, first[-1])
    need(chained == [0, 1, 2, 3] and recovered(w, s, 2) == first,
         "chain vs resume")
    z, zz = trace("PZP", 2), trace("PZP", 1)
    need(z == [2, 3, 0, 1] and zz == [1, 2, 0, 1] and
         z[-1] == zz[-1] and z != zz, "merged terminal hides different prefix")
    need(trace("PQ", 2)[-1] == 6 and trace("QP", 2)[-1] == 5, "order control")
    wrong_seam = trace("PQ", 2) + trace("P", 6)
    need(wrong_seam == [2, 3, 6, 6, 0] and wrong_seam != first, "duplicate seam")
    fixed = trace(w, 4)
    need(fixed == [4, 5, 3, 4] and trace(w, fixed[-1]) == fixed and
         trace(w, first[-1]) != first, "fixed-point blind spot")
    rejected(lambda: trace("PX", 1), "invalid paper symbol")
    rejected(lambda: trace(w, 7), "invalid initial state")
    rejected(lambda: recovered(w, s, -1), "invalid seam")
    print("word=PQP restart=2,3,6,0 continuation=0,1,2,3 seam_2_matches=yes")
    print("words=364 prefix_histories=2548 seams=14035")
    print("controls=continuation,merged_terminal,noncommutativity,duplicate_seam,fixed_point,bad_symbol,bad_seed,bad_seam")
    print("fictional static paper arithmetic only")


if __name__ == "__main__":
    main()
