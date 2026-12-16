import json
from itertools import product

SIZES = {"C": 2, "H": 2, "W": 2}
STRIDES = {"C": 8, "H": 4, "W": 1}
BASE = 1
RAW = (10, 11, 12, 250, 20, 21, 22, 250,
       110, 111, 112, 250, 120, 121, 122, 250)


def require(test, tag):
    if not test:
        raise ValueError(tag)


def offsets(order, sizes, strides, base):
    require(len(order) == len(sizes) and set(order) == set(sizes) == set(strides),
            "axis contract")
    require(all(n >= 0 for n in sizes.values()), "negative extent")
    return [base + sum(i*strides[axis] for axis, i in zip(order, coordinate))
            for coordinate in product(*(range(sizes[a]) for a in order))]


def compact(raw, selected):
    require(all(0 <= off < len(raw) for off in selected), "source bounds")
    return [raw[off] for off in selected]


def contiguous(order, sizes, strides):
    if 0 in sizes.values():
        return True
    expected = 1
    for axis in reversed(order):
        n = sizes[axis]
        if n > 1 and strides[axis] != expected:
            return False
        expected *= n
    return True


def main():
    planar = offsets("CHW", SIZES, STRIDES, BASE)
    interleaved = offsets("HWC", SIZES, STRIDES, BASE)
    dst = compact(RAW, interleaved)
    oracle = [10 + 100*c + 10*h + (w+1)
              for h in range(2) for w in range(2) for c in range(2)]
    require(planar == [1, 2, 5, 6, 9, 10, 13, 14], "planar witness")
    require(interleaved == [1, 9, 2, 10, 5, 13, 6, 14], "interleaved witness")
    require(dst == oracle == [11, 111, 12, 112, 21, 121, 22, 122], "values")
    require(contiguous("HWC", SIZES, {"C": 1, "H": 4, "W": 2}), "target")
    require(not contiguous("HWC", SIZES, STRIDES), "source view")
    require(not contiguous("CHW", SIZES, STRIDES), "source planar")
    require(tuple(sorted(compact(RAW, planar))) == tuple(sorted(dst)) and
            compact(RAW, planar) != dst, "checksum blind spot")
    require(250 in RAW[BASE:BASE+len(dst)], "prefix mutant")
    require(contiguous("HWC", {"H": 2, "W": 1, "C": 2},
                       {"H": 2, "W": 99, "C": 1}), "singleton axis")
    require(contiguous("HWC", {"H": 0, "W": 1, "C": 2}, STRIDES) and
            offsets("HWC", {"H": 0, "W": 1, "C": 2}, STRIDES, BASE) == [],
            "empty convention")
    require(not contiguous("HWC", SIZES, {"H": 4, "W": 2, "C": -1}), "reverse")
    try:
        compact(RAW, [-1])
    except ValueError as e:
        require(str(e) == "source bounds", "bounds tag")
    else:
        raise ValueError("negative tuple index must be rejected")
    print(json.dumps({"source_planar": planar, "target_source_walk": interleaved,
                      "packed": dst, "padding": 250, "logical_items": len(dst)},
                     sort_keys=True))


if __name__ == "__main__":
    main()
