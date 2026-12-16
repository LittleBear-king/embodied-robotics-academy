"""Synthetic byte-backed integer arrays; no arrays from external data."""
from itertools import product


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def offset(index, shape, strides, base, width, size):
    need(len(index) == len(shape) == len(strides), "rank")
    need(width > 0 and size >= width, "width")
    need(all(n >= 0 for n in shape), "shape")
    need(all(0 <= x < n for x, n in zip(index, shape)), "index")
    address = base + sum(x * step for x, step in zip(index, strides))
    need(0 <= address and address + width <= size, "address")
    return address


def values(buffer, shape, strides, base=0, width=2):
    result = []
    for index in product(*(range(n) for n in shape)):
        start = offset(index, shape, strides, base, width, len(buffer))
        result.append(int.from_bytes(buffer[start:start + width], "little"))
    return tuple(result)


def main():
    original = b"".join(x.to_bytes(2, "little") for x in (10, 11, 12, 20, 21, 22))
    need(values(original, (), (), base=4) == (12,), "scalar")
    need(values(original, (3,), (2,), base=6) == (20, 21, 22), "vector")
    need(values(original, (2, 3), (6, 2)) == (10, 11, 12, 20, 21, 22), "row order")
    transpose = values(original, (3, 2), (2, 6))
    need(transpose == (10, 20, 11, 21, 12, 22), "transpose order")
    compact = b"".join(x.to_bytes(2, "little") for x in transpose)
    need(values(compact, (3, 2), (4, 2)) == transpose and compact != original,
         "materialized order")
    need(values(original, (3, 2), (4, 2)) != transpose, "shape alone not enough")
    need(values(original, (2, 3), (6, -2), base=4) == (12, 11, 10, 22, 21, 20),
         "reverse columns")
    need(values(original, (2, 3), (0, 2)) == (10, 11, 12, 10, 11, 12), "alias rows")
    need(values(original, (0, 3), (6, 2)) == (), "empty")
    for args, error in [
        (((0,), (2, 3), (6, 2), 0, 2, 12), "rank"),
        (((0, 3), (2, 3), (6, 2), 0, 2, 12), "index"),
        (((1, 2), (2, 3), (6, 2), 1, 2, 12), "address"),
        (((0, 2), (2, 3), (6, -2), 0, 2, 12), "address"),
    ]:
        try:
            offset(*args)
        except ValueError as exc:
            need(str(exc) == error, "wrong rejection")
        else:
            raise RuntimeError("invalid layout read was accepted")
    print("scalar, vector, row-major and transposed logical orders checked")
    print("materialized transpose has changed bytes; shape alone does not imply logical order")
    print("negative stride, zero stride, empty shape and bounds controls passed")
    print("authored bytes only; no hardware, accelerator, model or network")


if __name__ == "__main__":
    main()
