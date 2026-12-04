from itertools import product
import json
import sys
import unittest


def archive(half, final, committed, frozen=True, visible=True, identity=True):
    if half <= 0 or min(final, committed) < 0 or committed > final or committed % half:
        return dict(status="invalid_scope")
    if not frozen or not visible or not identity:
        return dict(status="pending_evidence")
    oldest = max(0, final - 2 * half)
    start = max(committed, oldest)
    spans = []
    at = start
    closed = final - final % half
    while at < final:
        index = at // half
        end = min(final, (index + 1) * half)
        kind = "tail" if at >= closed else ("full" if at % half == 0 else "retained_suffix")
        spans.append(dict(kind=kind, half=index, offset=at % half, size=end-at))
        at = end
    return dict(status="ok", final=final, lost=(committed, start),
                retained=spans, tail=final % half)


def reference(half, final, committed):
    retained = {}
    for item in range(final):
        retained[item % (2 * half)] = item
    kept = sorted(item for item in retained.values() if item >= committed)
    missing = sorted(set(range(committed, final)) - set(kept))
    groups = {}
    for item in kept:
        groups.setdefault(item // half, []).append(item)
    rows = []
    for block, values in groups.items():
        first = values[0]
        if (block + 1) * half > final:
            kind = "tail"
        elif len(values) == half:
            kind = "full"
        else:
            kind = "retained_suffix"
        rows.append(dict(kind=kind, half=block, offset=first % half, size=len(values)))
    return dict(status="ok", final=final, lost=(committed, missing[-1]+1 if missing else committed),
                retained=rows, tail=final % half)


def report():
    return {
        "full_and_tail": archive(4, 11, 4),
        "oldest_lost": archive(4, 13, 4),
        "no_tail_exact": archive(4, 8, 4),
        "nothing_new": archive(4, 8, 8),
        "stop_requested_only": archive(4, 11, 4, frozen=False),
        "unconfirmed_visibility": archive(4, 11, 4, visible=False),
        "wrong_generation": archive(4, 11, 4, identity=False),
    }


class Tests(unittest.TestCase):
    def test_examples(self):
        r = report()
        self.assertEqual(r["full_and_tail"]["retained"], [
            dict(kind="full", half=1, offset=0, size=4),
            dict(kind="tail", half=2, offset=0, size=3)])
        self.assertEqual(r["oldest_lost"]["lost"], (4, 5))
        self.assertEqual(r["oldest_lost"]["retained"], [
            dict(kind="retained_suffix", half=1, offset=1, size=3),
            dict(kind="full", half=2, offset=0, size=4),
            dict(kind="tail", half=3, offset=0, size=1)])
        self.assertEqual(r["no_tail_exact"]["tail"], 0)
        self.assertEqual(r["nothing_new"]["retained"], [])
        for k in ("stop_requested_only", "unconfirmed_visibility", "wrong_generation"):
            self.assertEqual(r[k], dict(status="pending_evidence"))

    def test_grid(self):
        n = 0
        for half, final, watermark in product(range(1, 9), range(33), range(17)):
            committed = watermark * half
            result = archive(half, final, committed)
            if committed > final:
                self.assertEqual(result, dict(status="invalid_scope"))
            else:
                self.assertEqual(result, reference(half, final, committed))
                self.assertEqual(final-committed,
                                 result["lost"][1]-result["lost"][0] +
                                 sum(e["size"] for e in result["retained"]))
            n += 1
        self.assertEqual(n, 4488)

    def test_invalid(self):
        self.assertEqual(archive(0, 2, 0), dict(status="invalid_scope"))
        self.assertEqual(archive(3, -1, 0), dict(status="invalid_scope"))
        self.assertEqual(archive(3, 4, 1), dict(status="invalid_scope"))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
