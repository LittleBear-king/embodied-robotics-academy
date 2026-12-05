from itertools import product
from pathlib import Path
import json
import unittest

from model import diagnose

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())
POINTS=DATA["points"]
KEYS=list(POINTS)


def worlds(rows):
    return {name:[dict(zip(KEYS,p)) for p in product(*(row[k] for k in KEYS))]
            for name,row in rows.items()}


def survivor(expanded,observed):
    return sorted(name for name,possibles in expanded.items()
                  if any(observed.items()<=world.items() for world in possibles))


class Paper(unittest.TestCase):
    def test_story(self):
        r={s["id"]:diagnose(POINTS,DATA["hypotheses"],s) for s in DATA["scenarios"]}
        self.assertEqual(r["symptom"]["next"][0],(2,"publish",[2,2]))
        self.assertEqual(r["handoff"]["next"][0],(1,"act",[1,1]))
        self.assertEqual(r["specific"]["compatible"],["view_only"])
        self.assertEqual(r["unqualified"]["compatible"],r["symptom"]["compatible"])
        self.assertEqual(r["unqualified"]["ignored"],[(1,"scope"),(2,"window"),(3,"source")])
        self.assertEqual(r["contradiction"]["state"],"conflicting evidence")
        self.assertIsNone(r["contradiction"]["compatible"])
        self.assertEqual(r["outside_model"]["state"],"none in model")
        self.assertEqual(r["outside_model"]["compatible"],[])

    def test_worlds(self):
        checked=0
        for variants in product((False,True),repeat=4):
            grid={name:dict(row) for name,row in DATA["hypotheses"].items()}
            for name,p,widen in zip(grid,KEYS,variants):
                if widen:
                    grid[name][p]=[0,1]
            expanded=worlds(grid)
            for values in product((None,0,1),repeat=len(POINTS)):
                obs={k:v for k,v in zip(KEYS,values) if v is not None}
                rows=[("E",0,k,POINTS[k],v) for k,v in obs.items()]
                r=diagnose(POINTS,grid,dict(scope="E",window=(0,2),evidence=rows))
                remain=survivor(expanded,obs)
                self.assertEqual(r["compatible"],remain)
                ranking=[]
                if remain:
                    for key in set(KEYS)-set(obs):
                        result=[len(survivor(expanded,dict(obs,**{key:v}))) for v in (0,1)]
                        ranking.append((max(result),key,result))
                self.assertEqual(r["next"],sorted(ranking) or None)
                checked+=1
        self.assertEqual(checked,3888)

    def test_shift_and_duplicate(self):
        s=DATA["scenarios"][1]
        r=diagnose(POINTS,DATA["hypotheses"],s)
        shifted=dict(s,window=[a+8 for a in s["window"]],
                     evidence=[[k,t+8,*etc] for k,t,*etc in s["evidence"]])
        self.assertEqual(diagnose(POINTS,DATA["hypotheses"],shifted),r)
        self.assertEqual(diagnose(POINTS,DATA["hypotheses"],
                         dict(s,evidence=s["evidence"]+s["evidence"][:1])),r)
