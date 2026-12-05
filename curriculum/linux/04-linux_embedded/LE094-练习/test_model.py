import json
import re
import unittest
from itertools import groupby, product
from pathlib import Path

from model import replay, unique_objects


def cards(coordinates):
    return [{"seq":j,"event":e} for j,e in coordinates]


def oracle(coordinates):
    distinct = []
    issue = None
    dups = 0
    index = 0
    for (seq,e), block in groupby(coordinates):
        size = sum(1 for _ in block)
        normalized = len(distinct)
        if seq != normalized:
            issue = [index,"gap" if seq > normalized else "sequence-conflict"]
            break
        proposed = "".join(distinct) + e[0]
        if not re.fullmatch(r"o?s*c?", proposed) or not proposed.startswith("o"):
            issue = [index,"transition"]
            break
        distinct.append(e[0])
        index += size
        dups += size-1
    word = "".join(distinct)
    return {"status":"stopped" if issue else "complete" if word.endswith("c") else "prefix" if word else "empty",
            "accepted":len(word),"samples":word.count("s"),"duplicates":dups,"issue":issue,
            "permits_real_action":False}


class Replay(unittest.TestCase):
    def test_frozen(self):
        values = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        required = [
            ("empty",0,0,0,None), ("complete",3,1,2,None),
            ("prefix",2,1,0,None), ("stopped",1,0,0,[1,"gap"]),
            ("stopped",1,0,0,[1,"sequence-conflict"]), ("stopped",2,0,0,[2,"transition"]),
            ("stopped",2,1,0,[2,"sequence-conflict"]), ("stopped",0,0,0,[0,"transition"]),
        ]
        self.assertEqual([tuple(replay(case)[k] for k in
                         ("status","accepted","samples","duplicates","issue")) for case in values],required)

    def test_run_and_language_oracle(self):
        checked = 0
        alphabet = tuple(product(range(3), ("open","sample","close")))
        for n in range(5):
            for word in product(alphabet,repeat=n):
                self.assertEqual(replay(cards(word)),oracle(word))
                checked += 1
        self.assertEqual(checked,7381)

    def test_long_order(self):
        ordered = [(0,"open"), *((i,"sample") for i in range(1,99)), (99,"close")]
        ready = replay(cards(ordered))
        self.assertEqual((ready["status"],ready["accepted"],ready["samples"]),("complete",100,98))
        broken = cards([(0,"open"),(2,"close")])
        self.assertEqual(replay(broken),replay(broken+cards([(1,"sample")])))
        self.assertEqual(replay(cards([(0,"open"),(1,"close"),(1,"close")]))["duplicates"],1)

    def test_schema(self):
        for rows in ([{"seq":True,"event":"open"}], [{"seq":100,"event":"open"}],
                     [{"seq":0,"event":"note"}], [{"seq":0,"event":"open","memo":"paper"}],
                     [{"seq":0}], {"seq":0,"event":"open"}):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                replay(rows)
        with self.assertRaises(ValueError):
            json.loads('{"seq":0,"seq":1}',object_pairs_hook=unique_objects)
