import json
from pathlib import Path

def union_length(intervals):
    total = 0
    end = None
    for lo, hi in sorted(intervals):
        total += hi - (lo if end is None else min(hi, max(lo, end)))
        end = hi if end is None else max(end, hi)
    return total

def summarize(case):
    run, task, request, clock, start, finish = case["request"]
    if finish is None or finish <= start:
        return "invalid-request-window", None, None, None, 0, 0
    spans = []
    ignored = unresolved = 0
    for r, t, q, c, kind, lo, hi in case["events"]:
        if (r,t,q,c,kind) != (run,task,request,clock,"direct"):
            ignored += 1
        elif hi is None or hi < lo:
            unresolved += 1
        else:
            left, right = max(lo,start), min(hi,finish)
            if left < right:
                spans.append((left,right))
    elapsed = finish - start
    covered = union_length(spans)
    status = "partial" if unresolved or not case["covered"] else "bounded"
    return status, elapsed, covered, elapsed - covered, ignored, unresolved

def fixtures():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    for name, case in fixtures().items():
        print(name, *summarize(case))
