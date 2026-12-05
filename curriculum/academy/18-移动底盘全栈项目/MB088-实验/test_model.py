from itertools import product
from pathlib import Path
import copy
import json
import unittest
from model import assess,fingerprint,history

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())
ROLES=("cfg","cal","model")


def approved(data):
    rows=set()
    for release,g in data["register"].items():
        for material in data["objects"]:
            body=[material[role]["body"] for role in ROLES]
            descriptor=tuple((material[role]["id"],fingerprint(b)) for role,b in zip(ROLES,body))
            if descriptor!=tuple(zip(g["ids"],g["hashes"])):
                continue
            if {(b["target"],b["contract"]) for b in body}!={(g["target"],g["contract"])}:
                continue
            if tuple(body[2]["needs"])!=tuple(g["ids"][:2]):
                continue
            rows.add((release,g["target"],descriptor))
    return rows


class Paper(unittest.TestCase):
    def test_story(self):
        rows=history(DATA["register"],DATA["requests"],DATA["prior"])
        self.assertEqual([r["reason"] for r in rows],["tuple mismatch","missing role",
                         "content mismatch","target mismatch","dependency mismatch",
                         "contract mismatch","qualified"])
        self.assertTrue(all(r["before"]=="A" and r["after"]=="A" for r in rows[:-1]))
        self.assertEqual(rows[-1]["after"],"B")

    def test_relation(self):
        allowed=approved(DATA)
        self.assertEqual(len(allowed),2)
        n=0
        for versions,release,target,mutation in product(product(range(4),repeat=3),
                ("A","B","broken","other","Z"),("T","X"),("none","hint","body","role")):
            materials={r:copy.deepcopy(DATA["objects"][i][r]) for r,i in zip(ROLES,versions)}
            if mutation=="hint":
                materials["cfg"]["hint"]="rack-elsewhere"
            elif mutation=="body":
                materials["cfg"]["body"]["word"]="variant"
            elif mutation=="role":
                materials["cfg"]["role"]="model"
            descriptor=tuple((materials[r]["id"],fingerprint(materials[r]["body"])) for r in ROLES)
            oracle=mutation!="role" and (release,target,descriptor) in allowed
            request=dict(release=release,target=target,materials=materials)
            self.assertEqual(assess(DATA["register"],request)=="qualified",oracle)
            n+=1
        self.assertEqual(n,2560)

    def test_encoding(self):
        self.assertEqual(fingerprint({}),
            "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a")
        self.assertEqual(fingerprint({"a":1,"b":2}),fingerprint({"b":2,"a":1}))
        self.assertNotEqual(fingerprint({"a":[1,2]}),fingerprint({"a":[2,1]}))
