FACTS = frozenset({"three-window-marks", "one-marked-closed", "title-short", "source-catalogue", "archived-slip"})
CLAIMS = {
    "bounded closure": frozenset({"three-window-marks", "one-marked-closed"}),
    "title as cause": frozenset({"title-short", "one-marked-closed", "cause-bridge"}),
    "all cards received": frozenset({"receipt-birch", "receipt-lotus"}),
    "historical slip exists": frozenset({"archived-slip"}),
}
UNRELATED = "another-title-card"

def missing(claim, facts=FACTS):
    return CLAIMS[claim] - facts

def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")

check("bounded", missing("bounded closure"), frozenset())
check("cause gap", sorted(missing("title as cause")), ["cause-bridge"])
check("receipt gap", sorted(missing("all cards received")), ["receipt-birch", "receipt-lotus"])
check("history", missing("historical slip exists"), frozenset())
check("unrelated", sorted(missing("title as cause", FACTS | {UNRELATED})), ["cause-bridge"])
check("one addendum", sorted(missing("all cards received", FACTS | {"receipt-birch"})), ["receipt-lotus"])
check("matching addendum", missing("all cards received", FACTS | {"receipt-birch", "receipt-lotus"}), frozenset())
check("bounded claim loses premise", sorted(missing("bounded closure", FACTS - {"three-window-marks"})), ["three-window-marks"])
check("not inferred from empty", sorted(missing("historical slip exists", frozenset())), ["archived-slip"])
