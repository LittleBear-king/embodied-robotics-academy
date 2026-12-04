from itertools import product
import json
import sys
import unittest


def snapshot(full, summary):
    return tuple(sorted(full.items())), tuple(sorted(summary))


def stepper(events, size=2, reserve=1, alt=1):
    if size < 0 or not 0 <= reserve <= size or alt < 0:
        raise ValueError("invalid classroom capacity")
    full = {}
    summary = set()
    records = []
    for op, identity, family in events:
        if op == "request":
            if family not in ("critical", "normal"):
                status = "invalid_role"
            elif identity in full or identity in summary:
                status = "duplicate_active"
            else:
                room = size - len(full)
                if room > (reserve if family == "normal" else 0):
                    full[identity] = family
                    status = "full"
                elif family == "normal" and len(summary) < alt:
                    summary.add(identity)
                    status = "summary_only"
                else:
                    status = "denied"
        elif op == "release" and identity in full:
            del full[identity]
            status = "released"
        elif op == "flush" and identity in summary:
            summary.remove(identity)
            status = "summary_closed"
        else:
            status = "invalid_close"
        records.append((status, snapshot(full, summary)))
    return records


def from_history(events, size=2, reserve=1, alt=1):
    histories = {}
    out = []
    for op, identity, family in events:
        active = {name: sequence[-1] for name, sequence in histories.items()
                  if sequence and sequence[-1] not in ("released", "summary_closed")}
        full = {name: kind for name, kind in active.items() if kind != "summary_only"}
        summaries = {name for name, kind in active.items() if kind == "summary_only"}
        commit = None
        if op == "request":
            if family not in ("normal", "critical"):
                verdict = "invalid_role"
            elif identity in active:
                verdict = "duplicate_active"
            elif len(full) + 1 <= (size if family == "critical" else size-reserve):
                verdict = "full"
                commit = family
            elif family == "normal" and len(summaries) + 1 <= alt:
                verdict = commit = "summary_only"
            else:
                verdict = "denied"
        elif op == "release" and identity in full:
            verdict = commit = "released"
        elif op == "flush" and identity in summaries:
            verdict = commit = "summary_closed"
        else:
            verdict = "invalid_close"
        if commit is not None:
            histories.setdefault(identity, []).append(commit)
        final = {name: seq[-1] for name, seq in histories.items()}
        reduced = {name for name, kind in final.items() if kind == "summary_only"}
        out.append((verdict, snapshot({name: kind for name, kind in final.items()
                                     if kind in ("normal", "critical")}, reduced)))
    return out


def report():
    events = [
        ("request", "A1", "normal"), ("request", "B1", "normal"),
        ("request", "C1", "normal"), ("request", "X1", "critical"),
        ("request", "Y1", "critical"), ("release", "A0", ""),
        ("flush", "B1", ""), ("release", "A1", ""),
        ("request", "A2", "normal"), ("release", "A1", ""),
        ("release", "X1", ""), ("request", "Y1", "critical"),
    ]
    return dict(events=events, outcomes=stepper(events))


class Tests(unittest.TestCase):
    def test_example(self):
        out = report()["outcomes"]
        self.assertEqual([x[0] for x in out], [
            "full", "summary_only", "denied", "full", "denied", "invalid_close",
            "summary_closed", "released", "summary_only", "invalid_close",
            "released", "full"])
        self.assertEqual(out[1][1], out[2][1])
        self.assertEqual(out[3][1], out[4][1])
        self.assertEqual(out[4][1], out[5][1])
        self.assertEqual(out[8][1], out[9][1])

    def test_grid(self):
        alphabet = (("request", "a1", "normal"), ("request", "a2", "normal"),
                    ("request", "b1", "critical"), ("request", "b2", "critical"),
                    ("release", "a1", ""), ("release", "b1", ""),
                    ("flush", "a1", ""), ("release", "a0", ""))
        count = 0
        for size, reserve, alt in ((0, 0, 0), (1, 0, 0), (2, 1, 1), (3, 2, 2)):
            for events in product(alphabet, repeat=4):
                a = stepper(events, size, reserve, alt)
                self.assertEqual(a, from_history(events, size, reserve, alt))
                previous = ((), ())
                for verdict, state in a:
                    if verdict in ("denied", "invalid_close", "duplicate_active", "invalid_role"):
                        self.assertEqual(previous, state)
                    self.assertLessEqual(len(state[0]), size)
                    self.assertLessEqual(len(state[1]), alt)
                    previous = state
                count += 1
        self.assertEqual(count, 16384)

    def test_invalid(self):
        for config in ((-1, 0, 0), (2, 3, 0), (2, 1, -1)):
            with self.assertRaises(ValueError):
                stepper([], *config)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
