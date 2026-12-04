from itertools import product
import json
from pathlib import Path
import unittest

from model import compare, evaluate

PACK = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
BASE = PACK["base"]
CASES = {item["name"]: item for item in PACK["cases"]}


def pair(name):
    i = CASES[name]
    return [evaluate({**BASE, **i[side]}) for side in ("before", "after")]


class Config(unittest.TestCase):
    def test_minimal_and_transitive(self):
        self.assertEqual(compare(*pair("request-y")), {"T": ["m", "y"]})
        self.assertEqual(compare(*pair("power-off")), {"D": ["m", "n"], "T": ["m", "n"]})

    def test_first_active_and_explicit_off(self):
        for name, why in (("priority", "quiet-default"), ("explicit-off", "visible-request")):
            old, new = pair(name)
            self.assertEqual((old["values"]["T"], new["values"]["T"], new["origin"]), ("y", "n", why))

    def test_hidden_request_not_disabled_default(self):
        old, new = pair("hidden-request")
        self.assertEqual(compare(old, new), {})
        self.assertEqual((new["values"]["T"], new["visible"], new["request_ignored"]), ("y", False, True))

    def test_same_effect_has_different_origin(self):
        old, new = pair("different-origin-only")
        self.assertEqual(compare(old, new), {})
        self.assertEqual((old["origin"], new["origin"], new["clipped"]),
                         ("fast-default", "visible-request", True))

    def test_bad_input_is_not_n(self):
        for change in ({"bus": "x"}, {"request": False}, {"fast": "yes"}, {"extra": 1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                evaluate({**BASE, **change})

    def test_independent_allowed_set_enumeration(self):
        trits = ("n", "m", "y")
        allowed = {"n": "n", "m": "nm", "y": "nmy"}
        defaults = {(False, False): "m", (False, True): "y",
                    (True, False): "n", (True, True): "n"}
        n = 0
        for (bus, power, codec), (reveal, quiet, fast), request in product(
                product(trits, repeat=3), product((False, True), repeat=3), (None, *trits)):
            visible = reveal and bus != "n" and power != "n"
            pick = request if visible and request is not None else defaults[quiet, fast]
            t = [sym for sym in trits if all(sym in allowed[key] for key in (bus, power, pick))][-1]
            d = [sym for sym in trits if sym in allowed[t] and sym in allowed[codec]][-1]
            row = dict(bus=bus, power=power, codec=codec, reveal=reveal, quiet=quiet,
                       fast=fast, request=request)
            got = evaluate(row)
            self.assertEqual((got["values"], got["visible"]), ({"T": t, "D": d}, visible))
            n += 1
        self.assertEqual(n, 864)


if __name__ == "__main__":
    unittest.main()
