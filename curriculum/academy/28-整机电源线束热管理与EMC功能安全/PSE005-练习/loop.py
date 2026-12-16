"""A finite graph of fictional note handoffs, not a power circuit or equipment."""
from collections import deque
from dataclasses import dataclass, replace
import sqlite3


@dataclass(frozen=True)
class Edge:
    origin: str
    destination: str
    epoch: str = "paper-one"
    type: str = "handoff"


ROOT, LEAF = "desk", "task-card"
SCOPE = "paper-one"
FORWARD = (Edge(ROOT, "dispatch"), Edge("dispatch", LEAF))
RETURN = (Edge(LEAF, "receipt-bucket"), Edge("receipt-bucket", ROOT))
BASE = FORWARD + RETURN


def usable(edges):
    return tuple((e.origin,e.destination) for e in edges
                 if e.epoch == SCOPE and e.type == "handoff")


def path(edges, start, goal):
    queue = deque([(start, (start,))])
    seen = {start}
    while queue:
        current, trace = queue.popleft()
        if current == goal:
            return trace
        for a,b in sorted(edges):
            if a == current and b not in seen:
                seen.add(b)
                queue.append((b, trace+(b,)))
    return None


def sql_reaches(edges, base, target):
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE edges(a, b, epoch, kind)")
        db.executemany("INSERT INTO edges VALUES(?,?,?,?)",
                       ((x.origin,x.destination,x.epoch,x.type) for x in edges))
        (result,) = db.execute("""
          WITH RECURSIVE found(node) AS (
             SELECT :base
             UNION
             SELECT edges.b FROM edges JOIN found ON found.node=edges.a
             WHERE edges.epoch=:epoch AND edges.kind='handoff'
          )
          SELECT EXISTS(SELECT 1 FROM found WHERE node=:target)
        """, {"base":base, "target":target, "epoch":SCOPE}).fetchone()
    return bool(result)


def examine(shape):
    u = usable(shape)
    out, back = path(u, ROOT, LEAF), path(u, LEAF, ROOT)
    alt = sql_reaches(shape, ROOT, LEAF), sql_reaches(shape, LEAF, ROOT)
    if alt != (bool(out), bool(back)):
        raise RuntimeError("independent graph route disagreement")
    if out and back:
        if any((i,j) not in u for seq in (out,back) for i,j in zip(seq,seq[1:])):
            raise RuntimeError("invalid witness path")
    return out,back


fixtures = (
    ("full-loop", BASE, (True,True)),
    ("delivery-only", FORWARD, (True,False)),
    ("return-only", RETURN, (False,True)),
    ("observer-links-do-not-close", FORWARD + (
        Edge(LEAF,"observer",type="report"),Edge("observer",ROOT,type="report")), (True,False)),
    ("old-scope-return", FORWARD + tuple(replace(e,epoch="paper-two") for e in RETURN), (True,False)),
    ("reversed-exit", FORWARD + (RETURN[0],Edge(ROOT,"receipt-bucket")), (True,False)),
    ("unrelated-cycle", FORWARD + (Edge(ROOT,"other"),Edge("other",ROOT)), (True,False)),
    ("full-loop-with-reused-middle", (Edge(ROOT,"bridge"),Edge("bridge",LEAF),
       Edge(LEAF,"bridge"),Edge("bridge",ROOT)), (True,True)),
)
for label, edges, flags in fixtures:
    out, back = examine(edges)
    if (bool(out),bool(back)) != flags:
        raise RuntimeError(label + ": unexpected example")
    fmt = lambda p: " -> ".join(p) if p is not None else "MISSING"
    print(f"{label}: outbound={fmt(out)} ; return={fmt(back)}")
