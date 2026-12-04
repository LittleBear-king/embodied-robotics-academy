"""BF205: finite synthetic observation classes; Python standard library only."""
from collections import Counter
from itertools import product

LABELS = ("拜", "派", "卖", "带", "太", "耐", "赖", "盖", "慨", "害")
# The first field is outward visual code of a cartoon, not measured humans.
# The hidden field is deliberately unique but never used by the visual decoder.
ROWS = dict(zip(LABELS, zip("BBBTTTTKKK", range(10))))
PROFILE = {"BIAS": Counter({"派": 8, "拜": 1, "卖": 1})}


def signature(label, view):
    shape, _hidden = ROWS[label]
    if view == "front":
        return shape
    if view == "masked":
        return None
    if view == "aux":
        # Invented qualified observation, not an assertion about tongue visibility.
        return shape, label == "赖"
    raise ValueError("unknown view")


def candidates(view, observation):
    if view not in ("front", "masked", "aux"):
        raise ValueError("unknown view")
    if observation is None:
        return LABELS
    return tuple(x for x in LABELS if signature(x, view) == observation)


def status(values, observation):
    if observation is None:
        return "unobserved"
    return {0: "out_of_bank", 1: "single_in_bank"}.get(len(values), "ambiguous")


def audit():
    front = {x: candidates("front", signature(x, "front")) for x in LABELS}
    assert front["派"] == ("拜", "派", "卖")
    assert front["带"] == ("带", "太", "耐", "赖")
    assert front["慨"] == ("盖", "慨", "害")
    assert all(x in front[x] for x in LABELS)
    assert candidates("masked", None) == LABELS
    assert status(candidates("front", None), None) == "unobserved"
    assert status(candidates("front", "bad"), "bad") == "out_of_bank"
    assert status(candidates("front", "B"), "B") == "ambiguous"
    assert status(candidates("aux", ("T", True)), ("T", True)) == "single_in_bank"
    assert candidates("aux", ("T", False)) == ("带", "太", "耐")
    # Row-order tie breaking and priors are not a source of visual information.
    assert sum(x == front[x][0] for x in LABELS) == 3
    p = PROFILE["BIAS"]
    assert max(front["拜"], key=p.__getitem__) == "派" and len(front["拜"]) == 3
    # Masks must not be confused with an informative feature value of False.
    assert candidates("aux", None) != candidates("aux", ("T", False))
    assert sum(y in front[x] for x, y in product(LABELS, repeat=2)) == 34
    for bad in ("sound", ""):
        try:
            candidates(bad, None)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid view accepted")
    return front


if __name__ == "__main__":
    front = audit()
    print("参考/候选 " + " ".join(LABELS))
    for x, allowed in front.items():
        print(x + "        " + "  ".join("1" if y in allowed else "." for y in LABELS))
    print("covered=10/10; unique=0/10; matches=34/100; first-only=3/10")
    print("checks passed")
