def exact(rows):
    if not rows:
        raise ValueError("empty roster")
    d = sum((a == y) - (b == y) for a, b, y in rows if y is not None)
    u = sum(a != b for a, b, y in rows if y is None)
    return list(range(d-u, d+u+1, 2))


def check(ok):
    if not ok:
        raise RuntimeError("fixture failed")


x = None
sheet = [(1,0,1),(0,0,0),(0,1,0),(1,0,x),(1,1,x),(0,0,x),(0,0,1)]
for name, rows, expected in [
    ("worksheet", sheet, [1,3]),
    ("agreement", [(1,1,x),(0,0,x)], [0]),
    ("one_unknown", [(1,0,x)], [-1,1]),
    ("resolved", sheet[:3] + [(1,0,0)] + sheet[4:], [1]),
]:
    got = exact(rows)
    check(got == expected)
    check(exact([(b,a,y) for a,b,y in rows]) == sorted(-d for d in got))
    print(f"{name} N={len(rows)} possible={','.join(map(str,got))}")
known = [(a,b,y) for a,b,y in sheet if y is not None]
a_ok = sum(a == y for a,_,y in known)
b_ok = sum(b == y for _,b,y in known)
check(a_ok-b_ok-(len(sheet)-len(known)) < exact(sheet)[0])
check((a_ok-b_ok)*len(sheet) > exact(sheet)[-1]*len(known))
check(exact([(1,0,0)]) != exact([(1,0,x)]))
try:
    exact([])
except ValueError:
    pass
else:
    raise RuntimeError("empty accepted")
print("negative_controls=independent,filtered,default_zero,empty")
