from collections import Counter
from itertools import combinations, product

KEYS = ("K1", "K2")
COLORS = ("red","orange","blue")
MEMOS = ("missing","empty","read","show")
GROUP = {"red":"warm","orange":"warm","blue":"cold"}
FLAG = {"missing":"hidden","empty":"hidden","read":"text","show":"text"}


def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")


def transfer(s, version=1):
    k,c,m = s
    if k not in KEYS or c not in COLORS or m not in MEMOS:
        raise ValueError("not in the paper source domain")
    group = "middle" if version == 2 and c == "orange" else GROUP[c]
    return k,group,FLAG[m]


def reference_fiber(y, require_blue_text=False):
    k,g,f = y
    if k not in KEYS or g not in ("warm","cold") or f not in ("text","hidden"):
        raise ValueError("not in the paper target domain")
    colors = ("red","orange") if g == "warm" else ("blue",)
    memos = ("read","show") if f == "text" else ("missing","empty")
    return {(k,c,m) for c,m in product(colors,memos)
            if not (require_blue_text and c == "blue" and m in ("missing","empty"))}


def representative(y):
    k,g,f = y
    return k, ("red" if g == "warm" else "blue"), ("read" if f == "text" else "empty")


def main():
    sources = tuple(product(KEYS,COLORS,MEMOS))
    targets = tuple(product(KEYS,("warm","cold"),("hidden","text")))
    check("complete finite source", len(sources), 24)
    check("complete reachable target", set(transfer(s) for s in sources), set(targets))
    check("fixed color collision left", transfer(("K1","red","read")), ("K1","warm","text"))
    check("fixed color collision right", transfer(("K1","orange","read")), ("K1","warm","text"))
    check("fixed empty and unknown", transfer(("K1","blue","empty")),
          transfer(("K1","blue","missing")))
    check("fixed lost word", transfer(("K2","blue","read")),
          transfer(("K2","blue","show")))
    check("rule version changes only orange in witness", transfer(("K1","orange","read"),2),
          ("K1","middle","text"))
    check("rule version leaves red witness", transfer(("K1","red","read"),2),
          ("K1","warm","text"))
    check("empty semantic fiber with valid header", reference_fiber(("K1","cold","hidden"),True), set())
    check("ordinary cold hidden fiber nonempty", len(reference_fiber(("K1","cold","hidden"))), 2)

    counts = Counter()
    for y in targets:
        seen = {s for s in sources if transfer(s) == y}
        check("independent reference fiber", seen, reference_fiber(y))
        counts[len(seen)] += 1
        check("canonical representative right round trip", transfer(representative(y)), y)
        check("key is preserved in fiber", {s[0] for s in seen}, {y[0]})
        check("literal flag can be recovered", {s[2] in ("read","show") for s in seen},
              {y[2] == "text"})
        check("concrete color determined exactly in cold", len({s[1] for s in seen}) == 1,
              y[1] == "cold")
    check("cluster sizes", counts, {2:4,4:4})
    check("left roundtrip only fixed representatives",
          sum(representative(transfer(s)) == s for s in sources), 8)
    pair_count = collision_count = 0
    for s,u in combinations(sources,2):
        pair_count += 1
        if transfer(s) == transfer(u):
            collision_count += 1
            check("following projection preserves collapse", transfer(s)[1:], transfer(u)[1:])
    check("pair count", pair_count, 276)
    check("collision count", collision_count, 28)
    check("dropping key produces additional merge", len({transfer(s)[1:] for s in sources}), 4)
    try:
        transfer(("K1","gold","read"))
    except ValueError as exc:
        check("invalid new color rejected", str(exc), "not in the paper source domain")
    else:
        raise ValueError("paper color outside the source domain was accepted")
    print("HM047 offline paper schema projection PASS")
    print(f"sources={len(sources)}; targets={len(targets)}; pairs={pair_count}; colliding_pairs={collision_count}")
    print("fibers, chosen representatives, loss witnesses, empty semantic fiber and versions PASS")


if __name__ == "__main__":
    main()
