"""Finite paper seed addressing, not a quality PRNG or a training run."""
from itertools import permutations, product
import json
import sys
import unittest

VERSION = "paper-seed-v1"
BASES = (8, 4, 8, 3, 4)
N = 3072
JOBS = ((0, 0), (1, 0), (0, 1))
KINDS = ("initial_mm", "offset_mm", "action_code")


def address(root, lane, episode, purpose, index):
    fields = (root, lane, episode, purpose, index)
    count = 0
    for v, b in zip(fields, BASES):
        if type(v) is not int or not 0 <= v < b:
            raise ValueError("address outside paper namespace")
        count = b*count+v
    return count


def ticket(root, lane, episode, purpose, index):
    return (17*address(root,lane,episode,purpose,index)+29) % N


def scenario(root, lane, episode, extra_probe=False):
    if extra_probe:
        ticket(root,lane,episode,0,1)
    t = [ticket(root,lane,episode,p,0) for p in range(3)]
    return {"tickets": t, "initial_mm": t[0] % 11-5,
            "offset_mm": t[1] % 7-3, "action_code": t[2] % 3-1}


def keyed(order, extra_probe=False, root=2):
    return {f"{l}:{e}":scenario(root,l,e,extra_probe and (l,e)==(0,0)) for l,e in order}


def global_stream(order, extra_probe=False, root=2):
    """Bad control: depend on consumption order, same finite tape transformation."""
    index = root
    result = {}
    for l,e in order:
        if extra_probe and (l,e)==(0,0):
            index += 1
        result[f"{l}:{e}"] = (17*index+29) % N
        index += 1
    return result


def report():
    rev = JOBS[::-1]
    return {"version": VERSION, "seed_unit": "1", "field_units": ["mm", "mm", "1"],
            "root": 2, "keyed": keyed(JOBS), "keyed_reversed_extra_probe": keyed(rev,True),
            "global": global_stream(JOBS), "global_reversed": global_stream(rev),
            "global_extra_probe": global_stream(JOBS,True)}


class Checks(unittest.TestCase):
    def test_keyed_order_and_probe(self):
        ref = keyed(JOBS)
        self.assertEqual(ref["0:0"], {"tickets":[797,865,933],
                                     "initial_mm":0,"offset_mm":1,"action_code":-1})
        for order in permutations(JOBS):
            self.assertEqual(keyed(order,True),ref)

    def test_shared_stream_changes_assignment(self):
        self.assertEqual(global_stream(JOBS),{"0:0":63,"1:0":80,"0:1":97})
        self.assertEqual(global_stream(JOBS[::-1]),{"0:1":63,"1:0":80,"0:0":97})
        self.assertEqual(global_stream(JOBS,True)["1:0"],97)

    def test_repeat_root_is_not_new_episode(self):
        self.assertEqual(scenario(2,0,0),scenario(2,0,0))
        self.assertNotEqual(scenario(2,0,0)["tickets"],scenario(2,0,1)["tickets"])
        self.assertNotEqual(scenario(2,0,0)["tickets"],scenario(2,1,0)["tickets"])
        self.assertNotEqual(scenario(2,0,0)["tickets"],scenario(3,0,0)["tickets"])

    def test_equal_value_not_equal_identity(self):
        a,b = scenario(0,0,0),scenario(0,0,1)
        self.assertEqual(a["action_code"],b["action_code"])
        self.assertNotEqual(a["tickets"],b["tickets"])

    def test_domain_rejects_invalid_types_and_bounds(self):
        for i,b in enumerate(BASES):
            for bad in (-1,b,True,None):
                a = [0]*5
                a[i] = bad
                with self.assertRaises(ValueError):
                    ticket(*a)

    def test_independent_inverse_and_full_space(self):
        values = set()
        for a in product(*(range(b) for b in BASES)):
            t = ticket(*a)
            values.add(t)
            # 17*1265 = 1 mod 3072. Decode reversely via mixed-radix remainders.
            n = ((t-29)*1265) % 3072
            decoded = []
            for b in (4,3,8,4,8):
                n,r = divmod(n,b)
                decoded.append(r)
            self.assertEqual((n,tuple(decoded[::-1])),(0,a))
        self.assertEqual(values,set(range(3072)))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
