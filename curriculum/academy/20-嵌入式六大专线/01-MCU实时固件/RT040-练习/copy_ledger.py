from itertools import product
import json
import sys
import unittest


KINDS = ("view", "copy", "engine", "transform", "unverified")


def validate(spans):
    if any(i <= 0 or any(op not in KINDS for op in operations)
           for i, operations in spans):
        raise ValueError("outside classroom model")


def ledger(spans):
    validate(spans)
    known_ops = 0
    copy_bytes = 0
    engine_bytes = 0
    materialized = 0
    missing = 0
    for size, route in spans:
        for op in route:
            if op == "copy":
                known_ops += 1
                copy_bytes += size
            elif op == "engine":
                engine_bytes += size
            elif op == "transform":
                materialized += size
            elif op == "unverified":
                missing += 1
    status = ("known_copy" if known_ops else
              "indeterminate" if missing else "no_exact_cpu_copy_in_model")
    return dict(status=status, known_exact_cpu_ops=known_ops, known_exact_cpu_bytes=copy_bytes,
                known_engine_bytes=engine_bytes, known_transform_output=materialized,
                unverified_edges=missing)


def reference(spans):
    validate(spans)
    visits = {kind: set() for kind in KINDS}
    missing = set()
    for span, (count, route) in enumerate(spans):
        for pos in range(count):
            for stage, op in enumerate(route):
                token = (span, stage, pos)
                if op == "unverified":
                    missing.add((span, stage))
                else:
                    visits[op].add(token)
    exact = visits["copy"]
    status = ("known_copy" if exact else
              "indeterminate" if missing else "no_exact_cpu_copy_in_model")
    return {"status": status, "known_exact_cpu_ops": len({x[:2] for x in exact}),
            "known_exact_cpu_bytes": len(exact), "known_engine_bytes": len(visits["engine"]),
            "known_transform_output": len(visits["transform"]), "unverified_edges": len(missing)}


def report():
    whole = (7, ("engine", "view", "view"))
    return {name: ledger(spans) for name, spans in {
        "retained_view": [whole],
        "two_stage_copy": [(7, ("engine", "copy", "copy"))],
        "cross_tail_fallback": [(4, ("engine", "copy")), (3, ("engine", "copy"))],
        "transform_is_not_free": [(7, ("engine", "view", "transform"))],
        "unknown_wrapper": [(7, ("engine", "view", "unverified"))],
        "partly_proved": [(7, ("engine", "copy", "unverified"))],
    }.items()}


class Tests(unittest.TestCase):
    def test_report(self):
        r = report()
        self.assertEqual(r["retained_view"]["known_exact_cpu_bytes"], 0)
        self.assertEqual(r["two_stage_copy"]["known_exact_cpu_bytes"], 14)
        self.assertEqual(r["cross_tail_fallback"]["known_exact_cpu_bytes"], 7)
        self.assertEqual(r["cross_tail_fallback"]["known_exact_cpu_ops"], 2)
        self.assertEqual(r["transform_is_not_free"]["known_transform_output"], 7)
        self.assertEqual(r["unknown_wrapper"]["status"], "indeterminate")
        self.assertEqual(r["partly_proved"]["status"], "known_copy")
        self.assertEqual(r["partly_proved"]["unverified_edges"], 1)

    def test_grid(self):
        paths = tuple(product(KINDS, repeat=2))
        count = 0
        for a, b, x, y in product(range(1, 4), range(1, 4), paths, paths):
            inputs = [(a, x), (b, y)]
            self.assertEqual(ledger(inputs), reference(inputs))
            count += 1
        self.assertEqual(count, 5625)

    def test_contract(self):
        for bad in [[(0, ("view",))], [(2, ("guess",))], [(-1, ("copy",))]]:
            with self.assertRaises(ValueError):
                ledger(bad)
        self.assertEqual(ledger([]), reference([]))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
