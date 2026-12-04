"""Classify synthetic checkpoint cards; no persistence or hardware IO."""
from dataclasses import dataclass

STEPS=("enter","prepared","handed")

@dataclass(frozen=True)
class Mark:
    run: str
    build: str
    seq: int
    stage: str
    complete: bool

def read(cards):
    confirmed=set()
    incomplete=set()
    for r in cards:
        if (r.run,r.build)!=("this-paper","model-1"):
            continue
        if (type(r.seq) is not int or not 1<=r.seq<=len(STEPS)
            or STEPS[r.seq-1]!=r.stage or type(r.complete) is not bool):
            raise ValueError("invalid paper evidence")
        (confirmed if r.complete else incomplete).add(r.seq)
    prefix=0
    while prefix+1 in confirmed:
        prefix+=1
    return (STEPS[:prefix],tuple(i for i in sorted(confirmed) if i>prefix),
            tuple(sorted(incomplete)))
