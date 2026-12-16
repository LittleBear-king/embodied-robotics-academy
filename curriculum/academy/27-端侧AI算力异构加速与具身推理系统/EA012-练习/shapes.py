"""Paper tensor signatures only, no ONNX dependency or executable model."""
CONTRACT = {
    "features": ("float32", ("N", 4, 3)),
    "aux": ("float32", ("N", 1, 3)),
    "result": ("float32", ("N", 4, 3)),
}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify(signatures):
    need(set(signatures) == set(CONTRACT), "name mismatch")
    symbols = {}
    for name, (expected_type, expected_axes) in CONTRACT.items():
        actual_type, axes = signatures[name]
        need(actual_type == expected_type, "type mismatch")
        need(len(axes) == len(expected_axes), "rank mismatch")
        for width, expected in zip(axes, expected_axes):
            need(type(width) is int and width > 0, "unavailable dimension")
            if type(expected) is int:
                need(width == expected, "fixed axis mismatch")
            else:
                need(symbols.setdefault(expected, width) == width, "symbol mismatch")
    return symbols


def broadcast(left, right):
    result = []
    for i in range(1, max(len(left), len(right)) + 1):
        a = left[-i] if i <= len(left) else 1
        b = right[-i] if i <= len(right) else 1
        need(type(a) is int and type(b) is int and a > 0 and b > 0, "unavailable dimension")
        need(a == b or a == 1 or b == 1, "not broadcastable")
        result.append(max(a, b))
    return tuple(reversed(result))


def main():
    shapes = {
        "features": ("float32", (2, 4, 3)),
        "aux": ("float32", (2, 1, 3)),
        "result": ("float32", (2, 4, 3)),
    }
    need(verify(shapes) == {"N": 2}, "manual binding")
    need(verify(dict(reversed(list(shapes.items())))) == {"N": 2}, "name-order check")
    need(broadcast(shapes["features"][1], shapes["aux"][1]) == (2, 4, 3), "broadcast")
    need(broadcast((2, 4, 3), (1, 4, 3)) == (2, 4, 3), "math-only alternative")
    bad_broadcast = lambda: broadcast((2, 4, 3), (4,))
    for test, reason in [
        (lambda: verify(dict(shapes, aux=("float32", (1, 1, 3)))), "symbol mismatch"),
        (lambda: verify(dict(shapes, features=("float32", (2, 3, 4)))), "fixed axis mismatch"),
        (lambda: verify(dict(shapes, result=("float32", (2, 12)))), "rank mismatch"),
        (lambda: verify(dict(shapes, result=("float16", (2, 4, 3)))), "type mismatch"),
        (lambda: verify(dict(shapes, result=("float32", (None, 4, 3)))), "unavailable dimension"),
        (bad_broadcast, "not broadcastable"),
    ]:
        try:
            test()
        except ValueError as err:
            need(str(err) == reason, "wrong rejection")
        else:
            raise RuntimeError(f"missing error: {reason}")
    print("paper N=2, features (2,4,3), aux (2,1,3), result (2,4,3)")
    print("right-aligned broadcast works; contract rejects a mismatched N even if math could work")
    print("axis swap, rank, type, unknown size, conflicting broadcast controls rejected")
    print("signatures only; no tensor allocation, ONNX load, model execution or network")


if __name__ == "__main__":
    main()
