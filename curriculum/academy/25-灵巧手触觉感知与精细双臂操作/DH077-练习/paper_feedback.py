"""DH077: deterministic replay of invented paper-card records only."""
from dataclasses import dataclass, replace
from itertools import product
import numpy as np


MOVES = (-1, 0, 1)


@dataclass(frozen=True)
class Card:
    id: str
    kind: str
    parent: str | None
    value: int | None
    rule: str | None = None
    substitute: bool = False


def key(epoch, step, kind):
    return f"{epoch}/{step}/{kind}"


def insist(ok, label):
    if not ok:
        raise ValueError(label)


def valid_move(v):
    return type(v) is int and v in MOVES


def streaming(epoch, n, rows):
    insist(len(rows) == 1 + 3*n, "length")
    anchor = rows[0]
    insist((anchor.id, anchor.kind, anchor.parent) == (f"{epoch}/0/O","O",None), "identity")
    insist(type(anchor.value) is int, "anchor")
    observation, state, gap = anchor, anchor.value, 0
    for i in range(n):
        p, a, o = rows[1+3*i:4+3*i]
        insist((p.id,a.id,o.id) ==
               (f"{epoch}/{i}/P", f"{epoch}/{i}/A", f"{epoch}/{i+1}/O")
               and (p.kind,a.kind,o.kind) == ("P","A","O")
               and (p.parent,a.parent,o.parent) == (observation.id,p.id,a.id), "identity")
        v = observation.value
        expected = -1 if v is not None and v > 0 else int(v is not None and v < 0)
        insist(p.rule == "paper-v1" and valid_move(p.value) and p.value == expected, "rule")
        insist(valid_move(a.value) and a.substitute is (a.value != p.value), "adoption")
        state += a.value
        if o.value is None:
            gap += 1
        else:
            insist(type(o.value) is int and o.value == state, "observation")
        observation = o
    return ("compatible_incomplete" if gap else "complete", state, gap)


def batch(epoch, n, rows):
    insist(len(rows) == 1 + 3*n, "length")
    ids = [key(epoch, 0, "O")]
    expected_parent = {ids[0]: None}
    for j in range(n):
        o, p, a, f = (key(epoch, j, "O"), key(epoch, j, "P"),
                      key(epoch, j, "A"), key(epoch, j+1, "O"))
        ids.extend((p, a, f))
        expected_parent.update({p:o, a:p, f:a})
    insist([line.id for line in rows] == ids, "identity")
    index = {line.id:line for line in rows}
    for k in ids:
        insist(index[k].kind == k[-1] and index[k].parent == expected_parent[k], "identity")
    observations = [index[key(epoch, j, "O")].value for j in range(n+1)]
    initial = observations[0]
    insist(type(initial) is int, "anchor")
    for value in observations[1:]:
        insist(value is None or type(value) is int, "observation")
    choices = []
    for j in range(n):
        p, a = index[key(epoch,j,"P")], index[key(epoch,j,"A")]
        inp = observations[j]
        target = 0 if inp is None else -int(np.sign(inp))
        insist(p.rule == "paper-v1" and valid_move(p.value) and p.value == target, "rule")
        insist(valid_move(a.value) and a.substitute is (a.value != p.value), "adoption")
        choices.append(a.value)
    prefix = initial + np.cumsum(np.array([0]+choices, dtype=np.int64))
    for y, expected in zip(observations,prefix):
        insist(y is None or y == int(expected), "observation")
    gaps = sum(y is None for y in observations)
    return ("compatible_incomplete" if gaps else "complete", int(prefix[-1]), gaps)


def create(epoch, initial, choices, missing):
    records = [Card(key(epoch,0,"O"),"O",None,initial)]
    for step, move in enumerate(choices):
        old = records[-1]
        # Generate fixture via sum of recorded choices, not either replay implementation.
        signal = old.value if old.value is not None else 0
        suggestion = {-1:1,0:0,1:-1}[(signal>0)-(signal<0)]
        p, a = key(epoch, step, "P"), key(epoch, step, "A")
        observation = None if missing[step] else initial + sum(choices[:step+1])
        records.extend((Card(p,"P",old.id,suggestion,"paper-v1"),
                        Card(a,"A",p,move,substitute=(suggestion!=move)),
                        Card(key(epoch,step+1,"O"),"O",a,observation)))
    return records


def expect(rows, answer, count=3):
    for verify in (streaming,batch):
        try:
            result = verify("paper", count, rows)
        except ValueError as problem:
            result = str(problem)
        if result != answer:
            raise RuntimeError((verify.__name__, result, answer))


def patch(rows, i, **updates):
    return rows[:i] + [replace(rows[i], **updates)] + rows[i+1:]


def main():
    a = create("paper", 2, (0,-1,-1), (True,False,False))
    expect(a, ("compatible_incomplete",0,1))
    flat = create("paper", 0, (0,0,0), (False,False,False))
    expect(flat, ("complete",0,0))
    unknown = patch(flat, 3, value=None)
    expect(unknown, ("compatible_incomplete",0,1))
    # The stale value and the expected value are both zero, but not the same identity.
    stale = create("other", 0,(0,0,0),(False,False,False))[3]
    negatives = [
        (patch(flat,4,parent=stale.id), "identity"),
        (patch(flat,6,parent=flat[2].id), "identity"),
        (patch(flat,7,rule="unavailable"), "rule"),
        (patch(a,3,value=2), "rule"),
        (patch(a,2,substitute=False), "adoption"),
        (patch(a,2,value=None), "adoption"),
        (patch(flat,3,value=True), "observation"),
        (patch(flat,0,value=None), "anchor"),
        (flat[:-1], "length"),
    ]
    for rows, target in negatives:
        expect(rows, target)
    # Complete endpoint equals its prediction, while an earlier value is impossible.
    end = create("paper", 2,(-1,-1,1),(False,False,False))
    expect(patch(end,3,value=2), "observation")
    runs = masked = 0
    for steps in range(4):
        for initial, moves, missing in product(
            range(-2,3), product(MOVES,repeat=steps), product((False,True),repeat=steps)
        ):
            rows = create("paper", initial,moves,missing)
            gaps = sum(missing)
            masked += bool(gaps)
            expect(rows, ("compatible_incomplete" if gaps else "complete",
                          initial+sum(moves),gaps), steps)
            runs += 1
    print(f"paper-only trajectories={runs} masked={masked} named={4+len(negatives)}")
    print("shape-and-role; rule; adoption; observed-value; known-zero-is-not-missing")


if __name__ == "__main__":
    main()
