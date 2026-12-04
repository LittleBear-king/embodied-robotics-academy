import json
from pathlib import Path


def compare(plan, rows, baseline, candidate, context, budget):
    if (not all(isinstance(x, str) and x for x in (baseline, candidate, context))
            or baseline == candidate or type(budget) is not int or budget < 0
            or not plan or not all(isinstance(x, str) and x for x in plan) or len(set(plan)) != len(plan)):
        raise ValueError("contract")
    versions = (baseline, candidate)
    matched, foreign, seen = {}, [], set()
    for case, version, ctx, result, ticks in rows:
        key = (case, version, ctx)
        if (case not in plan or version not in versions or not isinstance(ctx, str) or not ctx
                or key in seen or result not in ("pass", "fail")
                or (result == "pass" and (type(ticks) is not int or ticks < 0))
                or (result == "fail" and ticks is not None)):
            raise ValueError("row")
        seen.add(key)
        if ctx != context:
            foreign.append(key)
        else:
            matched[case, version] = (result, ticks)
    pairs = {}
    for case in plan:
        a, b = (matched.get((case, v)) for v in versions)
        if a is None or b is None:
            pairs[case] = ("unpaired", None)
        elif a[0] == "pass" and b[0] == "fail":
            pairs[case] = ("functional-regression", None)
        elif a[0] == "fail":
            pairs[case] = ("baseline-failed", None)
        else:
            delta = b[1] - a[1]
            pairs[case] = ("slowdown" if delta > budget else "within", delta)
    codes = {status for status, _ in pairs.values()}
    verdict = ("reject" if {"functional-regression", "slowdown"} & codes else
               "incomplete" if {"unpaired", "baseline-failed"} & codes else "accept")
    return {"verdict": verdict, "pairs": pairs, "foreign": sorted(foreign)}


def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    print(json.dumps(compare(**fixture()), ensure_ascii=False))
