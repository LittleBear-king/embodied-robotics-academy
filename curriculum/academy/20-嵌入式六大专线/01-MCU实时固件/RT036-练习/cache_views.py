from itertools import product
import json
import sys
import unittest


def copies(events):
    memory, cache, dirty = 0, None, False
    observations = []
    audit = []
    for kind, value in events:
        if kind == "cpu_write":
            cache, dirty = value, True
        elif kind == "cpu_read":
            if cache is None:
                cache, dirty = memory, False
            observations.append(cache)
        elif kind == "engine_write":
            memory = value
        elif kind == "engine_read":
            observations.append(memory)
        elif kind == "clean":
            if dirty:
                memory, dirty = cache, False
        elif kind == "invalidate":
            cache, dirty = None, False
        elif kind != "barrier":
            raise ValueError("invalid event")
        audit.append((memory, cache, dirty))
    return observations, audit


def history(events):
    # Two independent journals: visible backing versions and unretired CPU tokens.
    backing = [0]
    cpu_marks = []
    observations = []
    audit = []
    for kind, value in events:
        if kind == "cpu_write":
            cpu_marks.append(("modified", value))
        elif kind == "cpu_read":
            if not cpu_marks or cpu_marks[-1][0] == "empty":
                cpu_marks.append(("fetched", backing[-1]))
            observations.append(cpu_marks[-1][1])
        elif kind == "engine_write":
            backing.append(value)
        elif kind == "engine_read":
            observations.append(backing[-1])
        elif kind == "clean":
            if cpu_marks and cpu_marks[-1][0] == "modified":
                backing.append(cpu_marks[-1][1])
                cpu_marks.append(("published", backing[-1]))
        elif kind == "invalidate":
            cpu_marks.append(("empty", None))
        elif kind != "barrier":
            raise ValueError("invalid event")
        tag, token = cpu_marks[-1] if cpu_marks else ("empty", None)
        audit.append((backing[-1], token, tag == "modified"))
    return observations, audit


def report():
    w, ew = ("cpu_write", 1), ("engine_write", 2)
    cr, er = ("cpu_read", 0), ("engine_read", 0)
    c, i, b = ("clean", 0), ("invalidate", 0), ("barrier", 0)
    paths = {
        "tx_without_visibility": (w, b, er),
        "tx_visible": (w, c, er),
        "rx_stale": (cr, ew, cr),
        "rx_visible": (cr, ew, i, cr),
        "rx_wrong_late_clean": (w, ew, c, er),
        "invalidate_discards_dirty": (w, i, er),
    }
    return {key: copies(events)[0] for key, events in paths.items()}


class Tests(unittest.TestCase):
    def test_witnesses(self):
        self.assertEqual(report(), dict(tx_without_visibility=[0], tx_visible=[1],
                                        rx_stale=[0, 0], rx_visible=[0, 2],
                                        rx_wrong_late_clean=[1],
                                        invalidate_discards_dirty=[0]))

    def test_grid(self):
        alphabet = ("cpu_write", "cpu_read", "engine_write", "engine_read",
                    "clean", "invalidate", "barrier")
        n = 0
        for plan in product(alphabet, repeat=5):
            events = [(event, i + 1) for i, event in enumerate(plan)]
            self.assertEqual(copies(events), history(events))
            n += 1
        self.assertEqual(n, 16807)

    def test_invalid(self):
        for f in (copies, history):
            with self.assertRaises(ValueError):
                f([("unknown", 0)])
            self.assertEqual(f([]), ([], []))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
