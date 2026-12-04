"""Synthetic ABI occupancy and an explicitly separate teaching codec."""

WIDTHS = {"kind": 1, "serial": 4, "flag": 2}

def rounded(value, alignment):
    return ((value + alignment - 1) // alignment) * alignment

def layout(fields):
    fields = tuple(fields)
    if not fields:
        raise ValueError("empty model")
    stop = 0
    maximum = 1
    placed = []
    for name, width, align in fields:
        if (type(name) is not str or not name or type(width) is not int
                or type(align) is not int or width not in (1, 2, 4, 8)
                or align not in (1, 2, 4, 8) or width % align
                or any(name == row[0] for row in placed)):
            raise ValueError("invalid synthetic field")
        start = rounded(stop, align)
        stop = start + width
        maximum = max(align, maximum)
        placed.append((name, start, stop))
    return (tuple(placed), maximum, rounded(stop, maximum))

def encode(kind, serial, flag):
    values = (kind, serial, flag)
    for key, value in zip(WIDTHS, values):
        if type(value) is not int or not 0 <= value < 256 ** WIDTHS[key]:
            raise ValueError("outside the contract")
    return b"".join(value.to_bytes(WIDTHS[key], "big")
                    for key, value in zip(WIDTHS, values))

def decode(record):
    if type(record) is not bytes or len(record) != 7:
        raise ValueError("exactly seven immutable bytes required")
    return record[0], int.from_bytes(record[1:5], "big"), int.from_bytes(record[5:7], "big")
