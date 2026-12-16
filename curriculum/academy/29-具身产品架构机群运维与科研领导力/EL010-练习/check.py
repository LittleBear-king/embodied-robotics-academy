from dataclasses import dataclass, replace
from hashlib import sha256


@dataclass(frozen=True)
class Record:
    epoch: int
    kind: str
    parents: tuple[str, ...]
    digest: str


def fingerprint(data):
    return sha256(data).hexdigest()


def entry(epoch, kind, parents, data):
    return Record(epoch, kind, tuple(parents), fingerprint(data))


BODY = {
    "cards-v1": b"paper_a,2\npaper_b,4\n",
    "rule-v1": b"sum nonnegative classroom counts\n",
    "sum-v1": b"6\n",
    "review-v1": b"confirmed against cards-v1 and rule-v1 only\n",
    "archive-v1": b"first exhibition packet\n",
}
REGISTER = {
    "cards-v1": entry(1,"input",(),BODY["cards-v1"]),
    "rule-v1": entry(1,"rule",(),BODY["rule-v1"]),
    "sum-v1": entry(1,"result",("cards-v1","rule-v1"),BODY["sum-v1"]),
    "review-v1": entry(1,"review",("sum-v1","cards-v1","rule-v1"),BODY["review-v1"]),
    "archive-v1": entry(1,"packet",("sum-v1","review-v1"),BODY["archive-v1"]),
}


def inspect(root, binder, contents):
    stack = set()
    checked = set()
    def visit(key):
        if key in stack:
            raise ValueError("cyclic provenance")
        if key in checked:
            return
        if key not in binder or key not in contents:
            raise ValueError("missing artifact or catalog entry")
        row = binder[key]
        if fingerprint(contents[key]) != row.digest:
            raise ValueError("bytes do not match recorded digest")
        stack.add(key)
        for p in row.parents:
            visit(p)
            if binder[p].epoch > row.epoch:
                raise ValueError("parent later than child")
        stack.remove(key)
        checked.add(key)
    visit(root)
    return sorted(checked)


def replay(data):
    read = []
    for line in data.decode("ascii").splitlines():
        name, number = line.split(",")
        if any(n == name for n,_ in read) or not name.startswith("paper_") or not number.isdecimal():
            raise ValueError("invalid classroom count")
        read.append((name,int(number)))
    return str(sum(number for _,number in read)).encode("ascii")+b"\n"


def current(claim, desired, register):
    if claim not in register or register[claim].kind != "review":
        return False
    parents = register[claim].parents
    relevant = {p for p in parents if register[p].kind in ("input","rule")}
    return set(desired) == relevant


def check(label,got,want):
    if got != want:
        raise AssertionError(f"{label}: {got!r} != {want!r}")
    print(f"{label}: {got}")


def reject(label,fn,expected):
    try:
        fn()
    except ValueError as exc:
        check(label,str(exc),expected)
    else:
        raise AssertionError(f"{label}: bad archive accepted")


def run():
    check("packet closure",inspect("archive-v1",REGISTER,BODY),sorted(REGISTER))
    check("catalog order has no effect",
          inspect("archive-v1",dict(reversed(list(REGISTER.items()))),BODY),sorted(REGISTER))
    check("replay bytes",replay(BODY["cards-v1"]),BODY["sum-v1"])
    crlf = BODY["cards-v1"].replace(b"\n",b"\r\n")
    check("equivalent parsed meaning",replay(crlf),BODY["sum-v1"])
    check("raw-file identity is stricter",fingerprint(crlf)==fingerprint(BODY["cards-v1"]),False)
    reject("wrong byte sequence",lambda:inspect("archive-v1",REGISTER,dict(BODY,**{"cards-v1":crlf})),
           "bytes do not match recorded digest")
    shrunken = {k:v for k,v in BODY.items() if k!="rule-v1"}
    reject("missing dependency",lambda:inspect("archive-v1",REGISTER,shrunken),
           "missing artifact or catalog entry")
    cyclic = dict(REGISTER,**{"cards-v1":replace(REGISTER["cards-v1"],parents=("archive-v1",))})
    reject("cycle",lambda:inspect("archive-v1",cyclic,BODY),"cyclic provenance")
    bodies = dict(BODY,**{"cards-v2":b"paper_a,1\npaper_b,5\n"})
    catalog = dict(REGISTER,**{"cards-v2":entry(2,"input",(),bodies["cards-v2"])})
    check("same summary after input revision",replay(bodies["cards-v2"]),BODY["sum-v1"])
    check("old independent review does not transfer",current("review-v1",["cards-v2","rule-v1"],catalog),False)
    check("exact archived review scope is reusable",current("review-v1",["rule-v1","cards-v1"],catalog),True)
    check("partial scope does not prove the full review",current("review-v1",["cards-v1"],catalog),False)
    shifted = dict(REGISTER,**{"cards-v1":replace(REGISTER["cards-v1"],epoch=3)})
    reject("source cannot be later than its derived paper record",
           lambda:inspect("archive-v1",shifted,BODY),"parent later than child")
    check("later artifacts do not invalidate the scoped old archive",
          inspect("archive-v1",catalog,bodies),sorted(REGISTER))

if __name__ == "__main__":
    run()
