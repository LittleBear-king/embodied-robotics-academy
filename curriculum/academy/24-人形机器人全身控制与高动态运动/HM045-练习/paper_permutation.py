from itertools import product

TABLE = {"R": (1,2,3,0), "S": (0,3,2,1)}
ID = (0,1,2,3)


def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")


def by_table(word):
    result = ID
    for symbol in word:
        if symbol not in TABLE:
            raise ValueError("paper alphabet is R or S")
        result = tuple(TABLE[symbol][i] for i in result)
    return result


def by_formula(word):
    s,k = 1,0
    for symbol in word:
        if symbol == "R":
            k = (k+1)%4
        elif symbol == "S":
            s,k = -s,(-k)%4
        else:
            raise ValueError("paper alphabet is R or S")
    return s,k


def expand(s,k):
    return tuple((s*i+k)%4 for i in ID)


def inverse_word(word):
    return "".join({"R":"RRR","S":"S"}[letter] for letter in reversed(word))


def missing_sign_bug(word):
    s,k = 1,0
    for symbol in word:
        if symbol == "R":
            k = (k+1)%4
        else:
            s = -s
    return expand(s,k)


def main():
    fixed = {"R":(1,2,3,0), "S":(0,3,2,1), "RS":(3,2,1,0), "SR":(1,0,3,2)}
    for w,value in fixed.items():
        check("hand fixture by table", by_table(w), value)
        check("hand fixture by formula", expand(*by_formula(w)), value)
    check("true commuting blocks", by_table("RRS"), by_table("SRR"))
    check("wrong reading order conspicuous", by_table("RS"[::-1]), fixed["SR"])
    check("missing older offset sign conspicuous", missing_sign_bug("RS"), fixed["SR"])
    check("unordered summary loses distinction", sorted(fixed["RS"]), sorted(fixed["SR"]))
    check("equal named corner insufficient", (by_table("S")[0],ID[0]), (0,0))
    check("different named corner discloses distinction", (by_table("S")[1],ID[1]), (3,1))
    check("mistaken inverse does not undo original", by_table("RSRRRS")[0], 2)
    all_words = tuple("".join(w) for n in range(6) for w in product("RS",repeat=n))
    first = None
    grouped = {}
    for w in all_words:
        literal = by_table(w)
        check("independent formula", expand(*by_formula(w)), literal)
        check("inverse paper word", by_table(w+inverse_word(w)), ID)
        key = (w.count("R"), w.count("S"))
        older = grouped.setdefault(key, (w,literal))
        if first is None and older[1] != literal:
            first = older[0],w,next(i for i in ID if older[1][i] != literal[i])
    check("shortest against occurrence-count rule", first, ("RS","SR",0))
    params = tuple(product((-1,1),range(4)))
    check("all normal forms reached", set(by_formula(w) for w in all_words), set(params))
    for (s,k),(t,l) in product(params,repeat=2):
        f,g = expand(s,k),expand(t,l)
        gf = tuple(g[f[i]] for i in ID)
        fg = tuple(f[g[i]] for i in ID)
        check("direct composition", gf, expand(t*s,(t*k+l)%4))
        check("exchange iff exact congruence", gf == fg, ((t-1)*k-(s-1)*l)%4 == 0)
    for evaluate in (by_formula,by_table):
        try:
            evaluate("R?")
        except ValueError as exc:
            check("alphabet rejection", str(exc), "paper alphabet is R or S")
        else:
            raise ValueError("unknown paper symbol unexpectedly accepted")
    print("HM045 offline paper label counterexample PASS")
    print(f"word_cases={len(all_words)}; named_corner_comparisons={4*len(all_words)}; mapping_pairs={len(params)**2}")
    print("shortest witness RS/SR at original corner 0; equal and negative witnesses PASS")


if __name__ == "__main__":
    main()
