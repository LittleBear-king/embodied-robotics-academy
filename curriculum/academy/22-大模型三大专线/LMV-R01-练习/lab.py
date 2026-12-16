from bisect import bisect_left
from unicodedata import normalize

def index(raw):
    text = raw.decode("utf-8")
    rows = [(0, 0, 0)]
    b = u = 0
    for i, c in enumerate(text, 1):
        b += len(c.encode("utf-8"))
        u += len(c.encode("utf-16-le")) // 2
        rows.append((i, b, u))
    return rows

def project(rows, source, target, left, right):
    if left > right:
        raise ValueError("reversed")
    axis = [r[source] for r in rows]
    result = []
    for p in (left, right):
        i = bisect_left(axis, p)
        if i == len(rows) or p != axis[i]:
            raise ValueError("not a boundary")
        result.append(rows[i][target])
    return tuple(result)

def check(name, ok):
    if not ok:
        raise AssertionError(name)
    print("ok " + name)

def fails(f):
    try:
        f()
    except ValueError:
        return True
    return False

raw = "甲A\U0001f9ea" .encode() + "e\u0301乙".encode()
r = index(raw)
print("boundaries", " ".join(",".join(map(str, row)) for row in r))
check("oracle", r == [(0,0,0),(1,3,1),(2,4,2),(3,8,4),(4,9,5),(5,11,6),(6,14,7)])
check("span", project(r, 2, 1, 2, 6) == (4, 11))
check("roundtrip", all(project(r,t,s,*project(r,s,t,r[i][s],r[j][s])) == (r[i][s],r[j][s]) for s in range(3) for t in range(3) for i in range(len(r)) for j in range(i,len(r))))
for name, pair in [("inside-byte",(1,1,3)),("inside-surrogate",(2,3,4)),("reversed",(0,4,3)),("past-end",(1,0,15)),("negative",(1,-1,3))]:
    s, a, b = pair
    check(name, fails(lambda: project(r,s,0,a,b)))
for name, hexed in [("overlong","c080"),("surrogate","eda080"),("too-large","f4908080"),("truncated","e794"),("continuation","80"),("bad-tail","e74180")]:
    check(name, fails(lambda: index(bytes.fromhex(hexed))))
nfc = normalize("NFC", raw.decode()).encode()
check("normalization-new-revision", raw != nfc and index(nfc)[-1] == (5,13,6))
check("same-length-new-revision", raw != raw.replace(b"A",b"B") and r == index(raw.replace(b"A",b"B")))
check("empty", index(b"") == [(0,0,0)] and project(index(b""),0,2,0,0) == (0,0))
