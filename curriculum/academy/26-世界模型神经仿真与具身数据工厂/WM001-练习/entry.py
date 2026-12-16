import hashlib
import json
from dataclasses import dataclass, replace

MARKS = ("O", "X", "Y", "P")
SOURCE = ((0, 0), (12, 0), (0, 8), (3, 5))
LOCAL = ((0, 0), (12000, 0), (0, 8000), (3000, 5000))
BOARD = ((20000, 30000), (20000, 42000), (12000, 30000), (15000, 33000))
TX, TY = (20000, 30000)

@dataclass(frozen=True)
class Record:
    key: str
    role: str
    unit: str
    frame: str
    operation: str
    parents: tuple
    points: tuple

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def fingerprint(r):
    data = (r.key, r.role, r.unit, r.frame, r.operation, r.parents, r.points)
    return hashlib.sha256(json.dumps(data, separators=(",", ":")).encode("ascii")).hexdigest()

root = Record("table", "authored", "mm", "tile_local", "authored_fixture",
              (), tuple(zip(MARKS, SOURCE)))
scaled = Record("scaled", "canonical", "um", "tile_local", "mm_to_um",
                (fingerprint(root),), tuple(zip(MARKS, LOCAL)))
board = Record("shown", "review", "um", "paper_board", "turn_plus90_translate",
               (fingerprint(scaled),), tuple(zip(MARKS, BOARD)))
CONTRACT = {
    "table": ("authored", "mm", "tile_local", "authored_fixture", None),
    "scaled": ("canonical", "um", "tile_local", "mm_to_um", "table"),
    "shown": ("review", "um", "paper_board", "turn_plus90_translate", "scaled"),
}

def twice_area(points):
    o, x, y = points[:3]
    return (x[0]-o[0])*(y[1]-o[1]) - (x[1]-o[1])*(y[0]-o[0])

def squared(a, b):
    return sum((x-y)**2 for x,y in zip(a,b))

def check(records):
    by_key = {r.key: r for r in records}
    need(len(by_key) == len(records) and by_key.keys() == CONTRACT.keys(), "inventory")
    for key, (role, unit, frame, operation, parent) in CONTRACT.items():
        r = by_key[key]
        need((r.role,r.unit,r.frame,r.operation) == (role,unit,frame,operation), "type:"+key)
        hashes = () if parent is None else (fingerprint(by_key[parent]),)
        need(r.parents == hashes, "edge:"+key)
        need(tuple(k for k,_ in r.points) == MARKS, "marks:"+key)
        need(all(len(v) == 2 and all(type(n) is int for n in v) for _,v in r.points), "points:"+key)
    a,b,c = (tuple(p for _,p in by_key[key].points) for key in CONTRACT)
    need(a == SOURCE, "source")
    need(b == tuple((1000*x, 1000*y) for x,y in a), "scale")
    need(twice_area(b) == twice_area(c) == 96000000, "orientation")
    need(all(squared(b[i],b[j]) == squared(c[i],c[j]) for i in range(4) for j in range(i)), "distance")
    need(c == tuple((TX-y, TY+x) for x,y in b) == BOARD, "witness")
    return c

def reject(f, why):
    try:
        f()
    except ValueError as exc:
        need(str(exc) == why, "wrong_rejection")
    else:
        raise ValueError("bad_accept")

def main():
    need(check((root, scaled, board)) == BOARD, "paper")
    reject(lambda: check((root, scaled, replace(board, unit="mm"))), "type:shown")
    reject(lambda: check((root, scaled, replace(board, parents=(fingerprint(root),)))), "edge:shown")
    mirrored = replace(board, points=tuple(zip(MARKS, ((TX+y, TY+x) for x,y in LOCAL))))
    need(all(squared(BOARD[i],BOARD[j]) == squared(mirrored.points[i][1],mirrored.points[j][1])
             for i in range(4) for j in range(i)), "mirror_preserves_distances")
    reject(lambda: check((root, scaled, mirrored)), "orientation")
    translated = replace(board, points=tuple(zip(MARKS, ((x+1,y) for x,y in BOARD))))
    reject(lambda: check((root, scaled, translated)), "witness")
    stale_root = replace(root, points=tuple(zip(MARKS, SOURCE[:-1]+((4,5),))))
    reject(lambda: check((stale_root, scaled, board)), "edge:scaled")
    print("paper_board O/X/Y/P:", BOARD)
    print("scaled and board twice signed area=96000000 um^2")
    print("unit, parent, reflection, translation, stale source rejected")
    print("typed fictional provenance only; no CAD, simulator or device")

if __name__ == "__main__":
    main()
