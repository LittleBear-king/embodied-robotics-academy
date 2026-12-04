"""Compare synthetic resources and four-sample image errors, not host performance."""
import itertools
import json
import sys
from fractions import Fraction

SCOPE, GEN, FORMAT, GEOMETRY, RANGE = "line-q", 3, "Y8", (2, 2), (0, 255)
IDS = tuple(range(8))
GROUPS = ("calm", "detail")
ROLES = {"setup": "initialization", "main": "worker", "support": "orchestration"}
NEGATIVES = """duplicate_plan missing_plan wrong_group wrong_scope old_generation wrong_format
wrong_geometry wrong_range duplicate_result bad_result_id wrong_reference wrong_endpoint
early_adoption past_cutoff missing_pixels pixel_wrong_type sample_outside payload_for_drop
ambiguous_state missing_setup duplicate_cpu missing_cpu negative_cpu wrong_cost_scope
overlap_cpu_role""".split()
DEADLINE, CUTOFF, BUDGET, LIMIT = 4, 81, 50, 4


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def ref(i):
    scale = (0, 2, 4, 6) if i < 4 else (0, 40, 2, 42)
    return tuple(64 + 4 * i + o for o in scale)


def regular_ages():
    return [2, 2, 2, 2, 3, 3, 3, 4]


def fixture(name, costs, setup, shifts, ages, absent=None, absence="dropped"):
    plans, results, costs_table = [], [], []
    nonce = "work:" + name
    costs_table.append((-1, "setup", "initialization", nonce, setup))
    for i in IDS:
        plans.append((i, GROUPS[int(i >= 4)], SCOPE, GEN, FORMAT, GEOMETRY, RANGE))
        status = absence if absent is not None and i in absent else "adopted"
        pixels = tuple(x + shifts[i] for x in ref(i)) if status == "adopted" else None
        t = 10 * i + ages[i] if status == "adopted" else None
        results.append((i, SCOPE, GEN, FORMAT, GEOMETRY, RANGE, f"ref:{i}",
                        "receiver-applied", status, t, pixels))
        costs_table.extend([(i, "main", "worker", nonce, costs[i] - 1),
                            (i, "support", "orchestration", nonce, 1)])
    return nonce, plans, results, costs_table


def validate_plan(plans):
    seen = set()
    for i, group, src, gen, fmt, geo, value_range in plans:
        need(i not in seen, "duplicate_plan")
        need(i in IDS and group == GROUPS[int(i >= 4)], "wrong_group")
        need(src == SCOPE, "wrong_scope")
        need(gen == GEN, "old_generation")
        need(fmt == FORMAT, "wrong_format")
        need(geo == GEOMETRY, "wrong_geometry")
        need(value_range == RANGE, "wrong_range")
        seen.add(i)
    need(seen == set(IDS), "missing_plan")


def validate_result(results):
    rows = {}
    for i, src, gen, fmt, geo, value_range, tag, end, status, t, pixels in results:
        need(i in IDS, "bad_result_id")
        need(i not in rows, "duplicate_result")
        need(src == SCOPE, "wrong_scope")
        need(gen == GEN, "old_generation")
        need(fmt == FORMAT, "wrong_format")
        need(geo == GEOMETRY, "wrong_geometry")
        need(value_range == RANGE, "wrong_range")
        need(tag == f"ref:{i}", "wrong_reference")
        need(end == "receiver-applied", "wrong_endpoint")
        need(status in ("adopted", "dropped", "unknown"), "ambiguous_state")
        if status == "adopted":
            need(type(t) is int and t >= 10*i, "early_adoption")
            need(t <= CUTOFF, "past_cutoff")
            need(isinstance(pixels, tuple) and len(pixels) == 4, "missing_pixels")
            need(all(type(x) is int for x in pixels), "pixel_wrong_type")
            need(all(0 <= x <= 255 for x in pixels), "sample_outside")
        else:
            need(t is None and pixels is None, "payload_for_drop")
        rows[i] = (status, t, pixels)
    need(set(rows) == set(IDS), "missing state")
    return rows


def cpu(rows, nonce):
    totals = dict.fromkeys(ROLES, 0)
    seen = set()
    effective = dict.fromkeys(IDS, 0)
    for i, phase, owner, scope, cost in rows:
        need(scope == nonce, "wrong_cost_scope")
        need(ROLES.get(phase) == owner, "overlap_cpu_role")
        need((i == -1 and phase == "setup") or (i in IDS and phase != "setup"), "missing_cpu")
        need((i, phase) not in seen, "duplicate_cpu")
        need(type(cost) is int and cost >= 0, "negative_cpu")
        seen.add((i, phase))
        totals[phase] += cost
        if i >= 0:
            effective[i] += cost
    need((-1, "setup") in seen, "missing_setup")
    need(all((i, phase) in seen for i in IDS for phase in ("main", "support")), "missing_cpu")
    return totals, effective


def percentile(values, p):
    ordered = sorted(values)
    return None if not ordered else ordered[(len(ordered)*p+99)//100 - 1]


def ranks(seq):
    return [percentile(seq, p) for p in (50, 95)]


def err(base, output):
    return [(a-b)**2 for a,b in zip(base, output)]


def stringify(x):
    return int(x) if x is not None and x.denominator == 1 else (None if x is None else str(x))


def gate(cost, group_tails, late, dropped, unknown, budget=BUDGET, limit=LIMIT):
    if cost > budget or late or dropped or any(x is not None and x > limit for x in group_tails):
        return "FAIL"
    return "UNKNOWN" if unknown or None in group_tails else "PASS"


def evaluate(nonce, plans, results, costs_table):
    validate_plan(plans)
    rows = validate_result(results)
    by_stage, costs = cpu(costs_table, nonce)
    total = sum(by_stage.values())
    adopted = [i for i in IDS if rows[i][0] == "adopted"]
    dropped = [i for i in IDS if rows[i][0] == "dropped"]
    unknown = [i for i in IDS if rows[i][0] == "unknown"]
    ages = {i: rows[i][1] - 10*i for i in adopted}
    late = [i for i in adopted if ages[i] > DEADLINE]
    timely = [i for i in adopted if ages[i] <= DEADLINE]
    sses = {i: sum(err(ref(i), rows[i][2])) for i in adopted}
    groups = {}
    for index, group in enumerate(GROUPS):
        ids = range(4*index, 4*index+4)
        mse = [Fraction(sses[i], 4) for i in ids if i in sses]
        groups[group] = {"planned": list(ids),
                         "adopted": [i for i in ids if i in sses],
                         "mse_p": list(map(stringify, ranks(mse)))}
    pooled = Fraction(sum(sses.values()), 4*len(adopted)) if adopted else None
    result = {"cpu": total, "cpu_ledger": by_stage,
              "cpu_per_plan": str(Fraction(total, len(IDS))),
              "cpu_per_timely": str(Fraction(total, len(timely))) if timely else None,
              "cpu_per_attempt_p": ranks(costs.values()),
              "adopted": adopted, "dropped": dropped, "unknown": unknown, "late": late,
              "timely": timely, "age_p": ranks(ages.values()),
              "pooled_mse": None if pooled is None else str(pooled),
              "sse_by_id": sorted(sses.items()), "groups": groups,
              "gate": gate(total, [percentile([Fraction(sses[i],4) for i in g["adopted"]],95)
                                   for g in groups.values()], late, dropped, unknown)}
    return result


def dominates(a, b):
    return a != b and all(x <= y for x,y in zip(a,b))


def frontier(cases):
    eligible = {n: (c["cpu"], Fraction(c["pooled_mse"]), c["age_p"][1])
                for n,c in cases.items() if c["gate"] == "PASS"}
    return sorted(n for n,p in eligible.items() if not any(dominates(q,p) for q in eligible.values()))


def make(name):
    normal = regular_ages()
    fast = [2]*4 + [3]*4
    data = {
        "balanced": ([5]*4+[6,6,6,7], 5, [1]*4+[2]*4, normal),
        "adaptive": ([4]*4+[5,5,5,6], 4, [2]*8, normal),
        "dominated": ([5]*4+[6]*4, 4, [2]*8, normal),
        "economy": ([3]*4+[4]*4, 4, [1]*4+[3]*4, normal),
        "premium": ([6]*4+[7,7,7,8], 6, [1]*8, [2]*4+[3,3,4,5]),
        "skip_hard": ([3]*4+[1]*4, 2, [1]*8, fast, {4,5,6,7}, "dropped"),
        "missing_proof": ([4]*4+[5,5,5,6], 4, [2]*8, normal, {7}, "unknown"),
        "average_trap": ([3]*4+[4]*4, 4, [0]*7+[4], normal),
    }
    return fixture(name, *data[name])


def evidence():
    names = ("balanced","adaptive","dominated","economy","premium",
             "skip_hard","missing_proof","average_trap")
    cases = {name: evaluate(*make(name)) for name in names}
    nd = nr = ng = 0
    for seq in itertools.product(range(3), repeat=6):
        a,b = seq[:3],seq[3:]
        differences = [y-x for x,y in zip(a,b)]
        need(dominates(a,b) == (min(differences) >= 0 and max(differences) > 0), "dominance grid")
        nd += 1
    for seq,p in itertools.product(itertools.product(range(4), repeat=3),(1,50,95)):
        reference = next(k for k in range(4) if sum(x<=k for x in seq)*100>=p*len(seq))
        need(percentile(seq,p)==reference, "rank grid")
        nr += 1
    for budget,limit,late,dropped,unknown in itertools.product(range(40,43),range(3,6),
                                                               range(3),range(3),range(4)):
        target = ["PASS","UNKNOWN","FAIL"][max(2*(budget<41),2*(limit<4),2*bool(late),
                                                2*bool(dropped),int(unknown>0))]
        need(gate(41,[4,4],late,dropped,unknown,budget,limit)==target, "gate grid")
        ng += 1
    spatial = [err((100,)*4, x) for x in ((102,)*4,(104,100,100,100))]
    need(ranks([]) == [None,None],"empty ranks")
    return {"schema":"lv088.cpu-quality.v1","scope":[SCOPE,GEN],"planned":list(IDS),
            "contract":{"cpu_budget":BUDGET,"group_mse_limit":LIMIT,"age_limit":DEADLINE,
                        "cutoff":CUTOFF,"time_unit":"virtual-step","cpu_unit":"synthetic-core-unit"},
            "cases":cases,"frontier":frontier(cases),
            "spatial":{"global_mse":[sum(x)//4 for x in spatial],
                       "first_sample_error_squared":[x[0] for x in spatial]},
            "grids":{"dominance":nd,"ranks":nr,"gate":ng}}


def alter(row, i, value):
    entry = list(row)
    entry[i] = value
    return tuple(entry)


def reject(name):
    nonce, plans, results, costs = make("adaptive")
    plan_changes = {"wrong_group":(1,"detail"),"wrong_scope":(2,"wrong"),"old_generation":(3,2),
                    "wrong_format":(4,"RGB"),"wrong_geometry":(5,(1,4)),"wrong_range":(6,(16,235))}
    result_changes = {"bad_result_id":(0,8),"wrong_reference":(6,"ref:1"),
                      "wrong_endpoint":(7,"decoder-done"),"early_adoption":(9,-1),
                      "past_cutoff":(9,82),"missing_pixels":(10,(1,2)),
                      "pixel_wrong_type":(10,(1,2,True,4)),"sample_outside":(10,(0,1,2,256)),
                      "payload_for_drop":(8,"dropped"),"ambiguous_state":(8,"committed")}
    cost_changes = {"negative_cpu":(4,-1),"wrong_cost_scope":(3,"whole-host"),
                    "overlap_cpu_role":(2,"process-total")}
    if name in plan_changes:
        plans[0] = alter(plans[0], *plan_changes[name])
    elif name in result_changes:
        results[0] = alter(results[0], *result_changes[name])
    elif name in cost_changes:
        costs[1] = alter(costs[1], *cost_changes[name])
    elif name == "duplicate_plan":
        plans.append(plans[0])
    elif name == "missing_plan":
        plans.pop()
    elif name == "duplicate_result":
        results.append(results[0])
    elif name == "missing_setup":
        costs.pop(0)
    elif name == "duplicate_cpu":
        costs.append(costs[1])
    elif name == "missing_cpu":
        costs.pop()
    try:
        evaluate(nonce, plans, results, costs)
    except ValueError as exc:
        if str(exc) == name:
            print("REJECT " + name)
            return 231 + NEGATIVES.index(name)
        raise
    raise RuntimeError("negative accepted: "+name)


if __name__ == "__main__":
    if sys.argv[1:] == ["--evidence"]:
        print(json.dumps(evidence(),sort_keys=True,separators=(",",":")))
    elif len(sys.argv) == 3 and sys.argv[1] == "--reject" and sys.argv[2] in NEGATIVES:
        raise SystemExit(reject(sys.argv[2]))
    else:
        raise SystemExit("usage: --evidence | --reject NAME")
