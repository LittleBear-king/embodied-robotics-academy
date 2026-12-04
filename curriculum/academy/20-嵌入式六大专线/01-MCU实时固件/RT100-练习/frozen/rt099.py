"""RT099 in-memory synthetic export. No files or endpoints are opened."""
from hashlib import sha256
from itertools import product
import json

ORDER = ("observed", "unknown", "unverified")
BASE = (3, None, 0, 2)

def text(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")

def digest(value):
    return sha256(value).hexdigest()

def create(rows, report, status):
    contents = {"inputs":text(rows),"report":text(report),"scope":text(status)}
    listing = tuple((name,digest(contents[name])) for name in sorted(contents))
    return contents, listing

def reproduce(rows):
    present = [x for x in rows if x is not None]
    return len(rows),len(present),sum(present)

def independent(rows):
    n,seen,total = 0,0,0
    for item in rows:
        n += 1
        if item is not None:
            seen += 1
            total += item
    return n,seen,total

def inspect_package(contents, listing, rows, status):
    names = [name for name,_ in listing]
    if sorted(names) != ["inputs","report","scope"] or set(contents) != set(names):
        return "inventory"
    if any(digest(contents[name]) != declared for name,declared in listing):
        return "digest"
    if contents["inputs"] != text(rows):
        return "input"
    if status != ("paper", "not-run") or contents["scope"] != text(status):
        return "scope"
    if contents["report"] != text(reproduce(rows)):
        return "replay"
    return "matched-paper"

def need(flag, details):
    if not flag:
        raise RuntimeError(details)

def main():
    status = ("paper","not-run")
    counts = (4,3,5)
    base, ls = create(BASE, counts, status)
    need(counts == reproduce(BASE) == independent(BASE), "hand base")
    prior = (3,0,0,2)
    fixtures = [
      (base, ls, BASE, status, "matched-paper"),
      (dict(base,report=b"[]"),ls,BASE,status,"digest"),
      (dict(base,extra=b"x"),ls,BASE,status,"inventory"),
      (base,ls+(ls[0],),BASE,status,"inventory"),
      (*create(prior, counts,status), BASE,status,"input"),
      (*create(BASE, (4,4,5),status), BASE,status,"replay"),
      (*create(BASE,counts,("paper","run")),BASE,("paper","run"),"scope"),
      (base,ls,BASE,("paper","run"),"scope"),
    ]
    for contents, listing, rows, tag, wanted in fixtures:
        need(inspect_package(contents,listing,rows,tag) == wanted, (wanted,listing))
    n = 0
    for length in range(6):
        for rows in product((None,0,1,3),repeat=length):
            answer = independent(rows)
            ok = create(rows,answer,status)
            bad = create(rows,(answer[0],answer[1],answer[2]+1),status)
            need(inspect_package(*ok,rows,status) == "matched-paper", ("ok",rows))
            need(inspect_package(*bad,rows,status) == "replay", ("bad",rows))
            n += 1
    print(f"frozen={len(fixtures)} rows={n} signed_or_device_evidence=not-run")
    print("base:",counts,"manifest:",ls)
if __name__ == "__main__":
    main()
