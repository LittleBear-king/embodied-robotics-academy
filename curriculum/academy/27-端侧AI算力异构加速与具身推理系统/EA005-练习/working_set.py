"""Paper byte offsets and synthetic pages; no OS, memory or device probes."""


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def pages(offsets, page_size, limit):
    need(type(page_size) is int and page_size > 0, "page size")
    need(type(limit) is int and limit > 0, "limit")
    need(all(type(x) is int and 0 <= x < limit for x in offsets), "offset")
    return tuple(x // page_size for x in offsets)


def suffix_counts(sequence, span):
    need(type(span) is int and span > 0, "span")
    return tuple(len(set(sequence[max(0, i + 1 - span):i + 1])) for i in range(len(sequence)))


def private_lru(sequence, slots):
    need(type(slots) is int and slots > 0, "slots")
    resident = []
    result = []
    for page in sequence:
        hit = page in resident
        if hit:
            resident.remove(page)
        elif len(resident) == slots:
            resident.pop(0)
        resident.append(page)
        result.append(hit)
    return tuple(result)


def main():
    rows = [4 * r + c for r in range(4) for c in range(4)]
    cols = [4 * r + c for c in range(4) for r in range(4)]
    row_seq, col_seq = pages(rows, 4, 16), pages(cols, 4, 16)
    need(row_seq == (0,) * 4 + (1,) * 4 + (2,) * 4 + (3,) * 4, "row sequence")
    need(col_seq == (0, 1, 2, 3) * 4, "column sequence")
    need(suffix_counts(row_seq, 3) == (1, 1, 1, 1) + (2, 2, 1, 1) * 3, "row suffix")
    need(suffix_counts(col_seq, 3) == (1, 2) + (3,) * 14, "column suffix")
    need(sum(private_lru(row_seq, 2)) == 12, "row hits")
    need(sum(private_lru(col_seq, 2)) == 0, "column hits")
    need(sum(private_lru(col_seq, 4)) == 12, "capacity sensitivity")
    need(pages([3, 4], 4, 16) == (0, 1), "page boundary")
    for call, error in [
        (lambda: pages([16], 4, 16), "offset"),
        (lambda: pages([0], 0, 16), "page size"),
        (lambda: suffix_counts(row_seq, 0), "span"),
    ]:
        try:
            call()
        except ValueError as exc:
            need(str(exc) == error, "wrong rejection")
        else:
            raise RuntimeError("invalid fixture accepted")
    print("16 synthetic accesses each, 4 distinct pages each")
    print("last-3 page-set peaks: row=2 column=3")
    print("private LRU toy hits with two slots: row=12 column=0; with four slots column=12")
    print("boundary and invalid-input controls passed; no OS, clock, memory or device probes")


if __name__ == "__main__":
    main()
