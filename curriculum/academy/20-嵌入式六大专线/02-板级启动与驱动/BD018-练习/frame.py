"""Categorize invented evidence. No memory, dump, or hardware format is accepted."""
from dataclasses import dataclass

VALID={
    "shape":("basic","extended"),
    "origin":("task","handler"),
    "site":("copy-step","listener","unknown"),
    "hint":("access","unknown"),
}

@dataclass(frozen=True)
class Card:
    run: str
    image: str
    key: str
    value: str

def classify(cards):
    found={}
    for row in cards:
        if (row.run,row.image)!=("paper-a","demo-v1"):
            continue
        if row.key not in VALID or row.value not in VALID[row.key]:
            raise ValueError("invalid paper card")
        if row.key in found and found[row.key]!=row.value:
            raise ValueError("conflicting paper cards")
        found[row.key]=row.value
    if set(found)!=set(VALID):
        return "missing",None,None
    if (found["shape"],found["origin"])!=("basic","task"):
        return "unsupported",None,None
    if found["site"]=="unknown":
        return "unresolved",None,None
    return "context",found["site"],found["hint"]
