"""Measurement-only accounting of invented mapping records. No external I/O."""
import json
from fractions import Fraction
from itertools import product
from sys import argv

def ledger(rows, expected, identity, epoch):
    seen = set()
    rss, pss, printed = 0, Fraction(), 0
    detail = {}
    for obj, who, when, pages in rows:
        if obj not in expected or obj in seen or (who, when) != (identity, epoch):
            return {"state": "rejected"}
        seen.add(obj)
        r, p = 0, Fraction()
        for size, mappings in pages:
            if type(size) is not int or type(mappings) is not int or size <= 0 or mappings <= 0:
                return {"state": "rejected"}
            r += size
            p += Fraction(size, mappings)
        detail[obj] = [r, str(p)]
        rss += r
        pss += p
        printed += p.numerator // (p.denominator * 1024)
    if seen != expected:
        return {"state": "unknown", "missing": sorted(expected-seen)}
    return {"state":"complete", "rss":rss, "pss":str(pss),
            "mapping_sum_kib":printed, "rollup_kib":pss.numerator // (pss.denominator * 1024),
            "detail":detail}

def row(obj, *pages, who="fiction-A", when=4):
    return (obj,who,when,pages)

def need(check, label):
    if not check:
        raise ValueError(label)

def report():
    def go(rows):
        return ledger(rows, {"A","B"}, "fiction-A", 4)
    a = go([row("A",(4096,5)),row("B",(4096,5))])
    b = go([row("A",(4096,5),(4096,5)),row("B")])
    need(a["rss"] == b["rss"] == 8192 and a["pss"] == b["pss"] == "8192/5", "equality")
    need((a["mapping_sum_kib"], b["mapping_sum_kib"], a["rollup_kib"])==(0,1,1), "formatting")
    negatives = [
        ([row("A")], "unknown"), ([row("B")], "unknown"), ([], "unknown"),
        ([row("A"),row("A")], "rejected"), ([row("C")], "rejected"),
        ([row("A",who="fiction-B")], "rejected"), ([row("B",when=3)], "rejected"),
        ([row("A",(0,1))], "rejected"), ([row("A",(4096,0))], "rejected"),
        ([row("A",(True,1))], "rejected"),
    ]
    for rows, state in negatives:
        need(go(rows)["state"] == state, repr(rows))
    need(go([row("A"),row("B")])["rollup_kib"] == 0, "known zero")
    grid = 0
    for u, v, w in product(range(9), repeat=3):
        # Each invented share is u/8, v/8 or w/8 KiB.
        rows = [row(k,*([(i*128,1)] if i else [])) for k,i in zip("ABC",(u,v,w))]
        c = ledger(rows, {"A","B","C"}, "fiction-A",4)
        expect_rollup, _ = divmod(u+v+w,8)
        expect_separate = int(u==8)+int(v==8)+int(w==8)
        need((c["rollup_kib"],c["mapping_sum_kib"])==(expect_rollup,expect_separate), "grid")
        need(0<=expect_rollup-expect_separate<=2, "bound")
        need(c == ledger(rows[::-1],{"A","B","C"},"fiction-A",4), "reversal")
        grid += 1
    return {"distributed":a,"concentrated":b,"negative_cases":len(negatives),"grids":grid}

if __name__ == "__main__":
    if argv[1:] != ["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
