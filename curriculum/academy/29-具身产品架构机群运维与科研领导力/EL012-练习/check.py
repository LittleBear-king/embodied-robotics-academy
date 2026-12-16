from dataclasses import dataclass

FIELDS = ("grid","legend","caption")
ALLOWED = {("g1","l1","c1"),("g2","l2","c1"),("g2","l2","c2")}
TARGET = ("g2","l2","c1")

@dataclass(frozen=True)
class Seen:
    instance: str
    snapshot: str
    field: str
    revision: str
    display: str = "spring"


def select(rows, instance, snapshot):
    if not instance or not snapshot:
        raise ValueError("instance and snapshot required")
    grouped = {f:set() for f in FIELDS}
    for row in rows:
        if (row.instance,row.snapshot) != (instance,snapshot):
            continue
        if row.field not in grouped or not row.revision:
            raise ValueError("undocumented dimension or empty identifier")
        grouped[row.field].add(row.revision)
    conflict = tuple(f for f in FIELDS if len(grouped[f])>1)
    missing = tuple(f for f in FIELDS if not grouped[f])
    vector = tuple(next(iter(grouped[f])) for f in FIELDS) if not missing and not conflict else None
    return vector, missing, conflict


def audit(rows,instance="paper/A",snapshot="s2"):
    vector, missing, conflict = select(rows,instance,snapshot)
    if conflict:
        return "conflicting-evidence", missing, conflict
    if vector is None:
        return "incomplete-snapshot", missing, conflict
    diff = tuple(f for f,v,w in zip(FIELDS,vector,TARGET,strict=True) if v!=w)
    verdict = ("unlisted-combination" if vector not in ALLOWED else
               "different-listed-vector" if diff else "matches-paper-baseline")
    return verdict,diff,vector


def book(values, instance="paper/A", snapshot="s2", label="spring"):
    return [Seen(instance,snapshot,f,v,label) for f,v in zip(FIELDS,values,strict=True)]


def check(label, got, want):
    if got != want:
        raise AssertionError(f"{label}: {got!r} != {want!r}")
    print(f"{label}: {got}")


def run():
    exact = book(TARGET)
    check("match for one coherent artifact",audit(exact),("matches-paper-baseline",(),TARGET))
    check("ordering and duplicate storage immaterial",audit(exact[::-1]+exact),audit(exact))
    check("same display name different pinned content",audit(book(("g1","l1","c1"))),
          ("different-listed-vector",("grid","legend"),("g1","l1","c1")))
    check("different label same pinned identifiers",audit(book(TARGET,label="summer")),audit(exact))
    check("matching dimensions cannot be assembled across snapshots",
          audit(exact[:2]+[Seen("paper/A","s3","caption","c1")]),
          ("incomplete-snapshot",("caption",),()))
    check("cannot borrow observation from another instance",
          audit(exact[:2]+[Seen("paper/B","s2","caption","c1")]),
          ("incomplete-snapshot",("caption",),()))
    check("conflicting records stay visible",audit(exact+[Seen("paper/A","s2","legend","l1")]),
          ("conflicting-evidence",(),("legend",)))
    check("each dimension known does not establish joint witness",audit(book(("g2","l1","c2"))),
          ("unlisted-combination",("legend","caption"),("g2","l1","c2")))
    check("baseline can differ while combination has classroom evidence",
          audit(book(("g2","l2","c2"))),("different-listed-vector",("caption",),("g2","l2","c2")))
    check("zero observations keep missing dimensions",audit([]),("incomplete-snapshot",FIELDS,()))
    check("historical comparison remains scoped",audit(exact+book(("g1","l1","c1"),snapshot="s1")),audit(exact))
    try:
        audit(exact+[Seen("paper/A","s2","scratch","later")])
    except ValueError as exc:
        check("unknown dimension refused",str(exc),"undocumented dimension or empty identifier")
    else:
        raise AssertionError("treated an unknown dimension as valid")

if __name__ == "__main__":
    run()
