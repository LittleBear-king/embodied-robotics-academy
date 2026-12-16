def plan(n, page, command, fault=""):
    if n < 0 or (n == 0 and page is not None) or (n > 0 and (page is None or not 1 <= page <= n)):
        return "INVALID"
    if command not in ("read", "prev", "next"):
        return "INVALID"
    if page is None:
        return "EMPTY|0|none|filter" if not fault else "PAGE|1/1|1|filter,heading"
    delta = {"read": 0, "prev": -1, "next": 1}[command]
    goal = page + delta
    if not 1 <= goal <= n:
        return "BOUNDARY"
    order = ["filter", "heading"]
    if goal > 1:
        order.append("prev")
    if goal < n:
        order.append("next")
    if fault:
        order.reverse()
    focus = "heading" if delta else "filter"
    return f"PAGE|{goal}/{n}|{focus}|{','.join(order)}"


cases = [
    ((0, None, "read"), "EMPTY|0|none|filter"),
    ((0, None, "next"), "EMPTY|0|none|filter"),
    ((0, 1, "read"), "INVALID"),
    ((1, None, "read"), "INVALID"),
    ((-1, None, "read"), "INVALID"),
    ((2, 3, "read"), "INVALID"),
    ((2, 1, "bad"), "INVALID"),
    ((1, 1, "read"), "PAGE|1/1|filter|filter,heading"),
    ((3, 1, "read"), "PAGE|1/3|filter|filter,heading,next"),
    ((3, 1, "prev"), "BOUNDARY"),
    ((3, 1, "next"), "PAGE|2/3|heading|filter,heading,prev,next"),
    ((3, 2, "next"), "PAGE|3/3|heading|filter,heading,prev"),
    ((3, 3, "next"), "BOUNDARY"),
    ((3, 3, "prev"), "PAGE|2/3|heading|filter,heading,prev,next"),
]
for i, (args, expected) in enumerate(cases):
    value = plan(*args)
    if value != expected:
        raise SystemExit(f"case {i} failed: {value!r}")
    print(f"{i}:{value}")
for i in (0, 10):
    args, expected = cases[i]
    if plan(*args, fault="deliberate") == expected:
        raise SystemExit("negative control not detected")
print("negative:empty-alias,reverse-order")
