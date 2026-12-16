"""WM055: fictional tabletop stamp records, pure offline Python."""
from itertools import product
from collections import Counter

REQUIRED = {
    ("obs", 1): {"kind", "version", "seq", "mm", "valid"},
    ("obs", 2): {"kind", "version", "seq", "um", "mask"},
    ("act", 1): {"kind", "version", "seq", "op", "ticks"},
    ("act", 2): {"kind", "version", "seq", "op", "ms"},
}
ENUMS = {1: ("stamp", "pass"), 2: ("stamp", "pass", "inspect")}


def fail(reason):
    return ("reject", reason)


def need(condition):
    if not condition:
        raise RuntimeError("witness failed")


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def table_decode(row):
    # Contract interpreter: header, field set, payload, semantics.
    if type(row) is not dict:
        return fail("header")
    kind, ver, seq = (row.get(k) for k in ("kind", "version", "seq"))
    if type(kind) is not str or kind not in ("obs", "act"):
        return fail("header")
    if not integer(ver, 1, 2) or not integer(seq, 0, 99):
        return fail("header")
    required = REQUIRED[kind, ver]
    optional = {"shade"} if (kind, ver) == ("obs", 2) else set()
    if not required <= row.keys() <= required | optional:
        return fail("fields")
    if kind == "obs":
        slot, factor, limit = ("mm", 1000, 40) if ver == 1 else ("um", 1, 40000)
        offset = row[slot]
        if ver == 1:
            valid = row["valid"]
            if type(valid) is not bool:
                return fail("mask")
        else:
            mask = row["mask"]
            if not integer(mask, 0, 1):
                return fail("mask")
            valid = mask == 1
        if not integer(offset, -limit, limit):
            return fail("number")
        shade = row.get("shade", 0)
        if not integer(shade, 0, 2):
            return fail("number")
        return ("obs", seq, factor * offset if valid else None, "shade" in row, shade)
    op = row["op"]
    if type(op) is not str or op not in ENUMS[ver]:
        return fail("enum")
    slot, factor, limit = ("ticks", 10, 40) if ver == 1 else ("ms", 1, 400)
    raw = row[slot]
    if not integer(raw, 0, limit):
        return fail("number")
    if (op == "stamp") != (raw > 0):
        return fail("semantics")
    return ("act", seq, op, factor * raw)


def branch_decode(r):
    # Independent specialization without table, unit helper, or enum array.
    if type(r) is not dict or type(r.get("kind")) is not str:
        return ("reject", "header")
    mark, gen, i = r["kind"], r.get("version"), r.get("seq")
    if mark not in ("obs", "act") or type(gen) is not int or not 1 <= gen <= 2:
        return ("reject", "header")
    if type(i) is not int or i < 0 or i > 99:
        return ("reject", "header")
    payload = {key for key in r if key not in ("kind", "version", "seq")}
    if mark == "obs" and gen == 1:
        if payload != {"mm", "valid"}:
            return ("reject", "fields")
        v, n = r["valid"], r["mm"]
        if type(v) is not bool:
            return ("reject", "mask")
        if type(n) is not int or n < -40 or n > 40:
            return ("reject", "number")
        return "obs", i, 1000 * n if v else None, False, 0
    if mark == "obs":
        if payload not in ({"um", "mask"}, {"um", "mask", "shade"}):
            return ("reject", "fields")
        flag, n, s = r["mask"], r["um"], r.get("shade", 0)
        if type(flag) is not int or flag not in (0, 1):
            return ("reject", "mask")
        if type(n) is not int or abs(n) > 40000 or type(s) is not int or s not in (0, 1, 2):
            return ("reject", "number")
        return "obs", i, n if flag else None, "shade" in payload, s
    if payload != ({"op", "ticks"} if gen == 1 else {"op", "ms"}):
        return ("reject", "fields")
    code = r["op"]
    if type(code) is not str or code not in {"stamp", "pass", "inspect"}:
        return ("reject", "enum")
    if gen == 1 and code == "inspect":
        return ("reject", "enum")
    if gen == 1:
        t = r["ticks"]
        if type(t) is not int or not 0 <= t <= 40:
            return ("reject", "number")
        out = 10 * t
    else:
        out = r["ms"]
        if type(out) is not int or not 0 <= out <= 400:
            return ("reject", "number")
    if (out == 0 and code == "stamp") or (out != 0 and code != "stamp"):
        return ("reject", "semantics")
    return "act", i, code, out


def enc_v1(canon):
    mark, i, *values = canon
    if mark == "obs":
        distance, has_shade, _ = values
        if has_shade or (distance is not None and distance % 1000):
            return None
        return dict(kind=mark, version=1, seq=i,
                    mm=0 if distance is None else distance // 1000, valid=distance is not None)
    op, ms = values
    if op == "inspect" or ms % 10:
        return None
    return dict(kind=mark, version=1, seq=i, op=op, ticks=ms // 10)


def fixtures():
    for field, unit, ver, values, masks in (
        ("mm", "valid", 1, (False, -41, -40, -1, 0, 2, 40, 41, 1.0), (True, False, 0, 1)),
        ("um", "mask", 2, (False, -40001, -40000, -1000, -3, 0, 1000, 40000, 40001, 1.0),
         (0, 1, 2, True))):
        for n, v, s, broken in product(values, masks, (None, -1, 0, 1, 2, 3, True),
                                       ("none", "missing value", "unknown key")):
            row = dict(kind="obs", version=ver, seq=2, **{field: n, unit: v})
            if s is not None:
                row["shade"] = s
            if broken == "missing value":
                del row[field]
            if broken == "unknown key":
                row["future"] = 0
            yield row
    for gen, code, duration, seq in product((1, 2, 3, True), ("stamp", "pass", "inspect", "other", []),
                                           (-1, 0, 1, 3, 10, 40, 41, 400, 401, True),
                                           (0, 99, 100, False)):
        slot = "ticks" if gen == 1 else "ms"
        yield dict(kind="act", version=gen, seq=seq, op=code, **{slot: duration})


def pair(candidates, allow_obs, allow_act):
    accepted = {}
    for kind, i, item in candidates:
        version = item["version"]
        allowed = allow_obs if kind == "obs" else allow_act
        if version not in allowed:
            return ("reject", "contract")
        result = table_decode(item)
        if result[0] == "reject":
            return result
        if result[:2] != (kind, i) or kind in accepted:
            return ("reject", "identity")
        accepted[kind] = result
    if set(accepted) != {"obs", "act"} or accepted["obs"][1] != accepted["act"][1]:
        return ("reject", "pair")
    return accepted["obs"], accepted["act"]


def main():
    counts, roundtrips = Counter(), Counter()
    for input_row in fixtures():
        t = table_decode(input_row)
        b = branch_decode(input_row)
        need(t == b)
        counts[t[1] if t[0] == "reject" else "accepted"] += 1
        if t[0] != "reject":
            down = enc_v1(t)
            roundtrips["blocked" if down is None else "exact"] += 1
            if down is not None:
                need(branch_decode(down) == t)
    o = dict(kind="obs", version=1, seq=7, mm=0, valid=True)
    a = dict(kind="act", version=2, seq=7, op="inspect", ms=0)
    need(pair([("obs", 7, o), ("act", 7, a)], {1}, {2}) ==
         (("obs", 7, 0, False, 0), ("act", 7, "inspect", 0)))
    need(pair([("obs", 7, o), ("act", 7, a)], {2}, {2}) == ("reject", "contract"))
    need(pair([("obs", 7, o), ("act", 7, a)], {1}, {1}) == ("reject", "contract"))
    need(pair([("obs", 7, o), ("act", 7, a)], {1, 2}, {1, 2})[1][2] == "inspect")
    need(pair([("obs", 7, o), ("act", 8, a)], {1}, {2}) == ("reject", "identity"))
    need(pair([("obs", 7, o), ("obs", 7, o)], {1}, {2}) == ("reject", "identity"))
    need(pair([("obs", 7, o), ("act", 8, dict(a, seq=8))], {1}, {2}) == ("reject", "pair"))
    need(table_decode(dict(o, valid=False)) == ("obs", 7, None, False, 0))
    v2 = dict(kind="obs", version=2, seq=7, um=0, mask=1, shade=0)
    need(table_decode(v2) == ("obs", 7, 0, True, 0) and enc_v1(table_decode(v2)) is None)
    need(table_decode(dict(v2, shade=True)) == ("reject", "number"))
    print("generated records:", sum(counts.values()))
    print("decode outcomes:", sorted(counts.items()))
    print("canonical old-version projection:", sorted(roundtrips.items()))
    print("mixed contract, identity, presence and zero witnesses: passed")


if __name__ == "__main__":
    main()
