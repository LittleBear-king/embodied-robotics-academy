from itertools import combinations, product

LIMITS = {"甲": (6, 4), "乙": (4, 2), "丙": (7, None)}
PARTS = tuple(LIMITS)

def review(origin, candidates, demand, band):
    if origin == "矛盾":
        return "证据冲突"
    if origin != "连续" or not candidates:
        return "身份待证"
    margins = [LIMITS[p][band] for p in candidates]
    if None in margins:
        return "资料待证"
    if min(margins) >= demand:
        return "范围内"
    if max(margins) < demand:
        return "范围外"
    return "取决于身份"

def independent(origin, candidates, demand, band):
    if origin == "矛盾":
        return "证据冲突"
    if not candidates or origin == "断链":
        return "身份待证"
    # 独立判据用确立的允许需求集合，不调用边界计算。
    eligible = {
        ("甲",0): set(range(7)), ("甲",1): set(range(5)),
        ("乙",0): set(range(5)), ("乙",1): set(range(3)),
        ("丙",0): set(range(8)),
    }
    outcomes = set()
    for part in candidates:
        key = (part,band)
        outcomes.add("未知" if key not in eligible else demand in eligible[key])
    return {"?": "资料待证", (True,): "范围内", (False,): "范围外",
            (False,True): "取决于身份"}["?" if "未知" in outcomes else tuple(sorted(outcomes))]

def check(condition, label):
    if not condition:
        raise RuntimeError(label)

def main():
    anchors = [
        ("连续", ("甲",), 4, 1, "范围内"),
        ("连续", ("乙",), 4, 1, "范围外"),
        ("连续", ("甲","乙"), 4, 1, "取决于身份"),
        ("连续", ("甲","乙"), 2, 1, "范围内"),
        ("连续", ("甲","乙"), 5, 1, "范围外"),
        ("连续", ("甲","丙"), 0, 1, "资料待证"),
        ("断链", ("甲",), 0, 0, "身份待证"),
        ("矛盾", ("甲",), 0, 0, "证据冲突"),
        ("连续", (), 0, 0, "身份待证"),
    ]
    for origin, candidates, demand, band, expected in anchors:
        check(review(origin,candidates,demand,band) == expected, expected)
        check(independent(origin,candidates,demand,band) == expected, expected)
    subsets = [s for n in range(4) for s in combinations(PARTS,n)]
    count = 0
    for origin,candidates,demand,band in product(
        ("连续","断链","矛盾"), subsets, range(9), range(2)
    ):
        check(review(origin,candidates,demand,band) ==
              independent(origin,candidates,demand,band), (origin,candidates,demand,band))
        count += 1
    print(f"手算 {len(anchors)} 项，独立复算 {count} 种组合。纯合成，不构成器件放行。")

if __name__ == "__main__":
    main()
