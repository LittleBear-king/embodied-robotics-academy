from hashlib import sha256
from itertools import combinations, product
import json

CATALOG = (
    ("A", 1, "入门", ("C", "D")), ("B", 1, "目录", ("D",)),
    ("C", 2, "图例", ("E",)), ("D", 1, "章号", ("E",)),
    ("E", 4, "色样", ()), ("X", 1, "未纳入本册", ("M",)),
)


def index(cards):
    rows = {}
    for key, version, text, deps in cards:
        if (not key or type(key) is not str or key in rows or type(version) is not int
                or version <= 0 or type(text) is not str
                or any(type(x) is not str or not x for x in deps)
                or len(deps) != len(set(deps))):
            raise ValueError("invalid paper catalog")
        rows[key] = version, text, tuple(sorted(deps))
    return rows


def digest(data):
    return sha256(data).hexdigest()


def lock(cards, roots):
    rows = index(cards)
    if not roots or any(type(root) is not str or not root for root in roots):
        raise ValueError("invalid roots")
    root_list = sorted(set(roots))
    visiting, done, post = set(), set(), []

    def visit(key):
        if key in visiting:
            raise ValueError("reachable cycle")
        if key in done:
            return
        if key not in rows:
            raise ValueError("reachable missing card")
        visiting.add(key)
        for dependency in rows[key][2]:
            visit(dependency)
        visiting.remove(key)
        done.add(key)
        post.append(key)

    for root in root_list:
        visit(root)
    cards = [{"id": key, "version": rows[key][0], "deps": rows[key][2],
              "sha256": digest(rows[key][1].encode("utf-8"))} for key in sorted(done)]
    doc = {"format": "paper-lock-1", "roots": root_list, "cards": cards}
    packed = json.dumps(doc, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return packed.encode("utf-8"), tuple(post)


def independent_closure(cards, roots):
    edges = {key: set(deps) for key, _, _, deps in cards}
    items = set(roots)
    while True:
        expanded = items | {dependency for key in items for dependency in edges[key]}
        if items == expanded:
            return sorted(items)
        items = expanded


def replace(cards, target, *, version=None, text=None, deps=None):
    return tuple((key, v if version is None else version,
                  s if text is None else text, d if deps is None else deps)
                 if key == target else (key, v, s, d) for key, v, s, d in cards)


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual!r} != {expected!r}")


def members(data):
    return [row["id"] for row in json.loads(data)["cards"]]


def require_precedence(cards, sequence):
    deps = {key: values for key, _, _, values in cards}
    for i, key in enumerate(sequence):
        require(all(x in sequence[:i] for x in deps[key]), True, "attachment first")


base, order = lock(CATALOG, ("A", "B"))
require(members(base), list("ABCDE"), "hand closure")
require_precedence(CATALOG, order)
require_precedence(CATALOG, ("E", "D", "B", "C", "A"))
require(members(lock(CATALOG, ("B",))[0]), list("BDE"), "root change")
outcomes = []
for label, trial in (
        ("version", replace(CATALOG, "C", version=3)),
        ("payload", replace(CATALOG, "E", text="色样附记")),
        ("edge", replace(CATALOG, "B", deps=("D", "E"))),
        ("unrelated", replace(CATALOG, "X", text="改写另一册"))):
    data, _ = lock(trial, ("B", "A"))
    require(members(data), members(base), "closure stays unchanged")
    expected = label != "unrelated"
    require(data != base, expected, label)
    outcomes.append((label, data != base))

possible = tuple(combinations("abcd", 2))
root_choices = [roots for length in range(1, 5) for roots in combinations("abcd", length)]
cases = 0
for use in product((False, True), repeat=len(possible)):
    edges = {edge for edge, flag in zip(possible, use) if flag}
    paper = tuple((key, 1, key, tuple(sorted(b for a, b in edges if a == key)))
                  for key in "abcd")
    for roots in root_choices:
        data, sequence = lock(paper, roots)
        require(members(data), independent_closure(paper, roots), "closure oracle")
        reordering = tuple((k, v, p, d[::-1]) for k, v, p, d in paper[::-1])
        require(lock(reordering, roots[::-1])[0], data, "canonical bytes")
        require_precedence(paper, sequence)
        cases += 1

bad = [(CATALOG, ()), (CATALOG, ("A", "X")),
       (replace(CATALOG, "E", deps=("A",)), ("A",)),
       (CATALOG + CATALOG[:1], ("A",)),
       (replace(CATALOG, "A", deps=("C", "C")), ("A",)),
       (replace(CATALOG, "C", version=0), ("A",))]
for cards, roots in bad:
    try:
        lock(cards, roots)
    except ValueError:
        continue
    raise RuntimeError("invalid paper catalog accepted")

print("locked", *members(base))
print("precedence", *order)
print("changes", *(f"{label}={state}" for label, state in outcomes))
print(f"lock_digest_hex_chars={len(digest(base))} matrix={cases} invalid={len(bad)}")
