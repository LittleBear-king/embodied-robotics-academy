"""Paper exhibit accession and synthetic receipt ledgers, only invented data."""
from itertools import permutations
from typing import NamedTuple

class Source(NamedTuple):
    accession: str
    parent: str
    rev: int
    glyph: str

class Receipt(NamedTuple):
    stub: str
    editor_role: str   # Fictional mechanical stamp role. No person exists.
    box: str

BASE = (
    Source("A01", "ROOT", 1, "curve"),
    Source("A02", "A01", 1, "turn"),
    Source("A03", "A02", 2, "fold"),
)
STUBS = (
    Receipt("S01", "amber-stamp", "box-a"),
    Receipt("S02", "gray-stamp", "box-b"),
    Receipt("S03", "green-stamp", "box-c"),
)
PUBLIC_COLUMNS = ("accession", "parent", "rev", "glyph")

def need(p, why):
    if not p:
        raise ValueError(why)

def project(sources):
    return tuple(sorted(tuple(row) for row in sources))

def render_deck(public):
    return "\n".join("|".join(map(str, row)) for row in public)

def parse_deck(rendered):
    result = {}
    for line in rendered.splitlines():
        row = line.split("|")
        need(len(row) == len(PUBLIC_COLUMNS), "foreign field")
        accession, parent, rev, glyph = row
        need(accession not in result, "duplicate")
        need(glyph in ("curve","turn","fold"), "undefined symbol")
        result[accession] = (parent, int(rev), glyph)
    for key, (parent, rev, glyph) in result.items():
        visited, p = {key}, parent
        while p != "ROOT":
            need(p in result, "orphan")
            need(p not in visited, "cycle")
            visited.add(p)
            p = result[p][0]
    return result

def walk(sources):
    by_key = {}
    for x in sources:
        need(x.accession not in by_key, "duplicate source")
        by_key[x.accession] = x
    visiting, done = set(), set()
    def visit(k):
        if k == "ROOT" or k in done:
            return
        need(k in by_key and k not in visiting, "invalid dependency")
        visiting.add(k)
        visit(by_key[k].parent)
        visiting.remove(k)
        done.add(k)
    for k in by_key:
        visit(k)
    return {k:(v.parent,v.rev,v.glyph) for k,v in by_key.items()}

def classroom_stage(deck, internal_receipts):
    # The stage accepts the sealed paper receipt ledger separately; projection only reads catalog.
    need(all(isinstance(r, Receipt) for r in internal_receipts), "invalid receipt object")
    return render_deck(project(deck))

def rejected(f):
    try:
        f()
    except ValueError:
        return
    raise RuntimeError("negative admitted")

def main():
    reference = classroom_stage(BASE, STUBS)
    tests = 0
    for rows in permutations(BASE):
        for stubs in permutations(STUBS):
            synthetic = tuple(Receipt(f"PORT{j+1}", src.editor_role, src.box) for j,src in enumerate(stubs))
            result = classroom_stage(rows, synthetic)
            need(result == reference, "accession output depends on receipt table")
            need(parse_deck(result) == walk(rows), "tree vs deck")
            tests += 1

    rejected(lambda: parse_deck(reference + "|S01"))
    rejected(lambda: parse_deck(reference.replace("A03|A02|2|fold","A03|A90|2|fold")))
    rejected(lambda: parse_deck(reference.replace("A01|ROOT|1|curve","A01|A03|1|curve")))
    rejected(lambda: parse_deck(reference+"\nA01|ROOT|1|curve"))
    bad_log = reference + "\nreceipt=box-a"
    need(bad_log != reference, "metadata/log counterexample")
    print("independent catalog invariance factor checks:", tests)
    print("known export fields:", PUBLIC_COLUMNS)
    print("rejected foreign field, orphan, cycle, duplicate; demonstrated external log drift")

if __name__ == "__main__":
    main()
