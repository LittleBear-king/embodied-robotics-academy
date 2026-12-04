"""Two paper DAGs, not a compiler, machine, OS, or memory-model simulator."""
import json
from pathlib import Path


def labels(items, minimum):
    if (type(items) is not list or len(items) < minimum or
            any(type(x) is not str or not x for x in items) or len(items) != len(set(items))):
        raise ValueError("labels")
    return set(items)


def edges(rows, domain):
    if type(rows) is not list:
        raise ValueError("edges")
    out = set()
    for pair in rows:
        if not labels(pair, 2) <= domain or len(pair) != 2:
            raise ValueError("edge")
        e = tuple(pair)
        if e in out:
            raise ValueError("duplicate edge")
        out.add(e)
    return out


def closure(domain, arrows):
    follow = {n: set() for n in domain}
    for a, b in arrows:
        follow[a].add(b)
    for n in domain:
        for a in domain:
            if n in follow[a]:
                follow[a].update(follow[n])
    if any(n in follow[n] for n in domain):
        raise ValueError("cycle")
    return follow


def relation(follow, first, second):
    if second in follow[first]:
        return "before"
    if first in follow[second]:
        return "reversed"
    return "open"


def assess(row):
    if set(row) != {"id", "order", "memory", "deps", "cuts", "observer", "pair"}:
        raise ValueError("fields")
    if type(row["id"]) is not str or not row["id"]:
        raise ValueError("id")
    order = row["order"]
    domain = labels(order, 2)
    memory = labels(row["memory"], 0)
    pair_domain = labels(row["pair"], 2)
    if not memory <= domain or len(pair_domain) != 2 or not pair_domain <= domain:
        raise ValueError("unknown node")
    first, second = row["pair"]
    cuts = row["cuts"]
    if (type(cuts) is not list or any(type(i) is not int or not 0 < i < len(order) for i in cuts)
            or len(cuts) != len(set(cuts))):
        raise ValueError("cut")
    compiler = edges(row["deps"], domain)
    observer = edges(row["observer"], domain)
    for i in cuts:
        compiler.update((a, b) for a in order[:i] for b in order[i:]
                        if a in memory and b in memory)
    c = relation(closure(domain, compiler), first, second)
    o = relation(closure(domain, observer), first, second)
    return dict(compiler=c, observer=o, both_before=c == "before" and o == "before")


def audit(rows):
    result = {}
    for row in rows:
        out = assess(row)
        if row["id"] in result:
            raise ValueError("duplicate id")
        result[row["id"]] = out
    return result


if __name__ == "__main__":
    p = Path(__file__).with_name("cases.json")
    print(json.dumps(audit(json.loads(p.read_text(encoding="utf-8"))), sort_keys=True))
