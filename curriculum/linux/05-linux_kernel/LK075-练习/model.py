"""Read and translate small synthetic interval cards; never opens system data."""
import json
from pathlib import Path


def natural(value):
    return type(value) is int and value >= 0


def combine(words):
    n = 0
    for w in words:
        n = (n << 32) + w
    return n


def contained(start, size, cap):
    return natural(start) and natural(size) and 0 < size <= cap - start


def walk(node, path, providers):
    witnesses = []
    if node["status"] not in (None, "okay", "ok"):
        return "disabled", witnesses
    if node["binding"] is not True:
        return "binding", witnesses
    address_cells, size_cells = node["bits"]
    words = node["reg"]
    if (type(address_cells) is not int or address_cells not in (1,2)
            or type(size_cells) is not int or size_cells != 1
            or type(words) is not list or len(words) != address_cells + size_cells
            or not all(natural(w) and w < 2**32 for w in words)):
        return "encoding", witnesses
    a, n = combine(words[:address_cells]), words[-1]
    cap = 2**(32*address_cells)
    if not contained(a, n, cap):
        return "extent", witnesses
    witnesses.append(("raw",a,n))
    last_parent = None
    for i, hop in enumerate(path):
        c, p = hop["child-cap"], hop["parent-cap"]
        if (not natural(c) or not natural(p) or c == 0 or p == 0
                or (last_parent is not None and last_parent != c)):
            return "domain", witnesses
        last_parent = p
        if not contained(a, n, c):
            return "extent", witnesses
        windows = hop.get("ranges")
        if windows is None:
            return "missing-range", witnesses
        if type(windows) is not list:
            return "window", witnesses
        if not windows:
            if not contained(a, n, p):
                return "extent", witnesses
            witnesses.append(("identity", i, a, a, n))
            continue
        if any(not isinstance(w,(list,tuple)) or len(w)!=3
               or not contained(w[0],w[2],c)
               or not contained(w[1],w[2],p) for w in windows):
            return "window", witnesses
        touching = [(j,b,d,s) for j,(b,d,s) in enumerate(windows)
                    if a < b+s and b < a+n]
        if len(touching) > 1:
            return "ambiguous", witnesses
        if not touching:
            return "uncovered", witnesses
        j,b,d,s = touching[0]
        if not b <= a or not contained(a-b,n,s):
            return "uncovered", witnesses
        y = d + a-b
        witnesses.append(("window", i, j, a, y, n))
        a = y
    witnesses.append(("root",a,n))
    ref = node["depends"]
    if type(ref) is not list or len(ref) != 2 or type(ref[0]) is not str or not ref[0]:
        return "dependency-shape", witnesses
    name, port = ref
    if name not in providers:
        return "provider", witnesses
    source = providers[name]
    if not natural(port) or port not in source["ports"]:
        return "parameter", witnesses
    witnesses.append(("dependency",name,port))
    if source["ready"] is not True:
        return "pending", witnesses
    return "candidate", witnesses


def main():
    demo = json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(walk(**demo),ensure_ascii=False))


if __name__ == "__main__":
    main()
