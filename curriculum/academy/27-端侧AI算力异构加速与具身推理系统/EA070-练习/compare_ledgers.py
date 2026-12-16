from itertools import combinations, product

EXPECTED = "simple"
KEYS = [("first", name, 1) for name in "ABCDEFGH"]
R, B, Y, X = (EXPECTED, "red"), (EXPECTED, "blue"), (EXPECTED, "yellow"), ("alternate", "red")
ALPHABET = {EXPECTED, "alternate"}
COLORS = {"red", "blue", "yellow"}


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual!r} != {expected!r}")


def normalize(records, directory):
    groups = {}
    foreign = 0
    for key, convention, color in records:
        if convention not in ALPHABET or color not in COLORS:
            raise ValueError("unknown value")
        if key not in directory:
            foreign += 1
        else:
            count, claims = groups.setdefault(key, [0, set()])
            groups[key][0] = count + 1
            claims.add((convention, color))
    return groups, foreign


def side(group, convention):
    count, claims = group
    if not claims:
        return "missing", "-", count, 0
    if len(claims) > 1:
        return "conflict", "-", count, len(claims)
    coding, color = next(iter(claims))
    if coding != convention:
        return "wrong", "-", count, 1
    return "ready", color, count, 1


def audit(directory, replay, witness):
    if len(directory) != len({key for key, _ in directory}):
        raise ValueError("duplicate directory identity")
    if any(convention not in ALPHABET for _, convention in directory):
        raise ValueError("bad directory convention")
    keys = {key for key, _ in directory}
    rg, rf = normalize(replay, keys)
    wg, wf = normalize(witness, keys)
    rows = []
    for key, convention in sorted(directory):
        a = side(rg.get(key, (0, set())), convention)
        b = side(wg.get(key, (0, set())), convention)
        result = "unknown"
        if a[0] == b[0] == "ready":
            result = "same" if a[1] == b[1] else "different"
        rows.append((key, a, b, result))
    return rows, rf, wf


def witness_rule(values):
    # A second perspective: existence, pairwise disagreement, then convention.
    if not values:
        return "missing", "-", 0, 0
    kinds = sum(values.index(v) == i for i, v in enumerate(values))
    if any(x != y for x, y in combinations(values, 2)):
        return "conflict", "-", len(values), kinds
    codings = [c for c, _ in values]
    if not all(c == EXPECTED for c in codings):
        return "wrong", "-", len(values), 1
    return "ready", values[0][1], len(values), 1


def make(key, claims):
    return [(key, c, v) for c, v in claims]


def fraction(numerator, denominator):
    return f"{numerator}/{denominator}" if denominator else "undefined"


def summary(rows):
    n = len(rows)
    same = sum(row[3] == "same" for row in rows)
    different = sum(row[3] == "different" for row in rows)
    comparable = same + different
    return (n, comparable, same, different, n - comparable,
            fraction(comparable, n), fraction(same, comparable), fraction(same, n))


directory = [(key, EXPECTED) for key in KEYS]
replay = [item for key, pile in zip(KEYS, [[R, R], [B], [Y], [], [], [R], [B],
          [Y, ("alternate", "yellow")]]) for item in make(key, pile)]
witness = [item for key, pile in zip(KEYS, [[R], [Y], [], [B], [], [X], [B, Y],
           [Y]]) for item in make(key, pile)]
replay += make(("second", "A", 1), [R])
witness += make(("first", "A", 2), [Y])
rows, rf, wf = audit(directory, replay, witness)
require([(a[0], b[0], d) for _, a, b, d in rows],
        [("ready", "ready", "same"), ("ready", "ready", "different"),
         ("ready", "missing", "unknown"), ("missing", "ready", "unknown"),
         ("missing", "missing", "unknown"), ("ready", "wrong", "unknown"),
         ("ready", "conflict", "unknown"), ("conflict", "ready", "unknown")], "hand rows")
totals = summary(rows)
require(totals, (8, 2, 1, 1, 6, "2/8", "1/2", "1/8"), "hand summary")
require((rf, wf), (1, 1), "foreign")
require(summary([]), (0, 0, 0, 0, 0, "undefined", "undefined", "undefined"), "empty")
require(summary(audit(directory, [], [])[0]),
        (8, 0, 0, 0, 8, "0/8", "undefined", "0/8"), "no comparison")

key = KEYS[0]
piles = [seq for length in range(3) for seq in product((R, B, X), repeat=length)]
cases = 0
for r, w in product(piles, repeat=2):
    d = [(key, EXPECTED)]
    sheet = audit(d, make(key, r), make(key, w))[0]
    a, b = witness_rule(r), witness_rule(w)
    independently = ("same" if a[1] == b[1] else "different") if a[0] == b[0] == "ready" else "unknown"
    require(sheet, [(key, a, b, independently)], "matrix")
    require(audit(d, make(key, r[::-1]), make(key, w[::-1]))[0], sheet, "row order")
    cases += 1

invalid = [(directory + directory[:1], []),
           ([(key, "unknown")], []),
           (directory, make(key, [(EXPECTED, "green")])),
           (directory, make(("second", "Z", 3), [("unknown", "red")]))]
for d, r in invalid:
    try:
        audit(d, r, [])
    except ValueError:
        continue
    raise RuntimeError("invalid input not rejected")

for key, a, b, result in rows:
    print(key[1], f"{a[0]}:{a[2]}/{a[3]}", f"{b[0]}:{b[2]}/{b[3]}", result)
print("total comparable same different unknown:", *totals[:5])
print("coverage agreement footprint:", *totals[5:])
print(f"foreign_replay={rf} foreign_witness={wf} matrix={cases} invalid={len(invalid)}")
