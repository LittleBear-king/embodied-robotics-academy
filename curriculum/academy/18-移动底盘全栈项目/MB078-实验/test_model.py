from pathlib import Path
from itertools import product
import json
import unittest
from model import fold

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())
TASK=("demo","first")


def oracle(cards):
    onsite=[(i,card) for i,card in enumerate(cards) if tuple(card[:2])==TASK]
    normalized=[(i,c) for i,c in onsite
                if i==min(j for j,d in onsite if d[2]==c[2])]
    cancels=[(i,c[2]) for i,c in normalized if c[3]=="cancel"]
    index,root=cancels[0] if cancels else (len(cards),None)
    done=any(i>index and c[3:]==("confirm",root) for i,c in normalized)
    route=[c[3:] for i,c in normalized if i<index]
    n=0
    while True:
        if ("block",n) not in route:
            present=True
            break
        place=route.index(("block",n))
        route=route[place+1:]
        n+=1
        if ("candidate",n) not in route:
            present=False
            break
        place=route.index(("candidate",n))
        route=route[place+1:]
    return ("canceled" if done else "canceling" if root is not None else "active",
            n,present if root is None else False,root)


class Offline(unittest.TestCase):
    def test_story(self):
        r=fold(DATA["task"],DATA["cards"])
        self.assertEqual(r["final"],("canceled",1,False,"A"))
        self.assertEqual([row["outcome"] for row in r["log"]],
            ["invalidate route","wrong generation","accept candidate","wrong task",
             "accepted cancellation","repeat","conflict","already in cancellation",
             "unmatched confirmation","task not active","accepted confirmation",
             "task not active","repeat"])
        self.assertEqual(r["log"][4]["after"],("canceling",1,False,"A"))

    def test_prefix_search(self):
        events=(("a","block",0),("b","candidate",1),("c","block",1),
                ("a","cancel","owner"),("d","cancel","owner"),
                ("x","confirm","a"),("y","confirm","d"),
                ("a","confirm","d"),("b","candidate",0))
        n=0
        for seq in product(events,repeat=4):
            cards=[TASK+e for e in seq]
            result=fold(TASK,cards)
            for end,row in enumerate(result["log"],1):
                self.assertEqual(row["after"],oracle(cards[:end]))
                n+=1
        self.assertEqual(n,26244)

    def test_distinct_order(self):
        a=TASK+("x","block",0)
        b=TASK+("y","cancel","owner")
        self.assertEqual(fold(TASK,[a,b])["final"],("canceling",1,False,"y"))
        self.assertEqual(fold(TASK,[b,a])["final"],("canceling",0,False,"y"))
        early=TASK+("ack","confirm","y")
        final=TASK+("ack2","confirm","y")
        r=fold(TASK,[early,b,early,final])
        self.assertEqual([x["outcome"] for x in r["log"]],
                         ["unmatched confirmation","accepted cancellation","repeat","accepted confirmation"])
