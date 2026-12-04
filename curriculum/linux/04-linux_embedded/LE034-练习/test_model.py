from pathlib import Path
from itertools import product
import json
import unittest

from model import Denied, evaluate, merge, replay, step_list

PACK = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))


def case(name):
    row = next(c for c in PACK["cases"] if c["name"] == name)
    return replay(row.get("context", PACK["context"]),
                  [PACK["catalog"][f] for f in row["supply"]], PACK["plans"][row["plan"]])


class Recipe(unittest.TestCase):
    def test_equal_effect_different_history(self):
        a, b = case("release"), case("quiet")
        self.assertEqual((a["status"], b["status"], a["effective"]), ("pass", "pass", b["effective"]))
        self.assertEqual(a["effective"], dict(CORE="y", BUS="y", FS="y", DIAG="n"))
        self.assertNotEqual(a["history"], b["history"])

    def test_wrong_context_order_or_same_name(self):
        for name, stage in (("reordered","plan"),("same-name-new-bytes","plan"),("foreign-source","identity")):
            self.assertEqual(case(name), dict(stage=stage, status="reject"))
        frag = dict(name="base", writes={"CORE":"y", "FS":"y"}, replace={})
        self.assertEqual(step_list([frag]), step_list([{**frag, "writes":{"FS":"y","CORE":"y"}}]))

    def test_override_not_inferred_from_correct_result(self):
        self.assertEqual((case("unapproved")["stage"], case("stale")["stage"]), ("merge","merge"))
        a, b = PACK["catalog"]["quiet"], dict(name="other",writes={"DIAG":"n"},replace={"DIAG":["quiet","n"]})
        with self.assertRaisesRegex(Denied, "unused-permit"):
            merge([a,b])

    def test_dependency_gap(self):
        a = case("limited")
        self.assertEqual((a["stage"],a["status"]), ("effective","reject"))
        self.assertEqual(a["clipped"], {"BUS":["y","m"],"FS":["y","m"]})

    def test_independent_history_search(self):
        marks = (None,"n","m","y")
        n = 0
        for values, lets in product(product(marks, repeat=3), product(("none","match","wrong"), repeat=2)):
            cards, permitted = [], []
            for pos, value in enumerate(values):
                earlier = [k for k in range(pos) if values[k] is not None]
                previous = [str(earlier[-1]), values[earlier[-1]]] if earlier else None
                policy = "none" if pos == 0 else lets[pos-1]
                license = ({} if policy == "none" else
                           {"CORE": previous if policy == "match" and previous else ["foreign","n"]})
                needs = bool(previous is not None and value is not None and value != previous[1])
                valid = (license.get("CORE") == previous and bool(license)) if needs else not license
                permitted.append(valid)
                cards.append(dict(name=str(pos), writes={} if value is None else {"CORE":value},
                                  replace=license))
            if all(permitted):
                got, _ = merge(cards)
                expected = next(([str(k), values[k]] for k in reversed(range(3)) if values[k] is not None), None)
                self.assertEqual(got.get("CORE"), expected)
            else:
                with self.assertRaises(Denied):
                    merge(cards)
            n += 1
        self.assertEqual(n, 576)

    def test_independent_legal_values(self):
        tiers = {"n":"n","m":"nm","y":"nmy"}
        n = 0
        for core,bus,fs,diag in product(tiers, repeat=4):
            b = [p for p in tiers if p in tiers[core] and p in tiers[bus]][-1]
            f = [p for p in tiers if p in tiers[core] and p in tiers[fs]][-1]
            d = [p for p in tiers if p in tiers[b] and p in tiers[diag]][-1]
            self.assertEqual(evaluate(dict(CORE=core,BUS=bus,FS=fs,DIAG=diag)),
                             dict(CORE=core,BUS=b,FS=f,DIAG=d))
            n += 1
        self.assertEqual(n, 81)


if __name__ == "__main__":
    unittest.main()
