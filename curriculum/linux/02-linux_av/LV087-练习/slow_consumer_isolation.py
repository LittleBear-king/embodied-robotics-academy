"""LV087: finite fan-out model, not a media runtime."""
import itertools
import json
import sys

LANES = ("F", "S")
ROLES = {"F": "adopt-f", "S": "adopt-s"}
STATES = ("proven", "blocked", "rejected", "evicted", "active", "queued", "unverified")
SOURCE, GENERATION, DOMAIN = "source-q", 4, "virtual-v7"
NEGATIVES = """duplicate_offer missing_offer wrong_branch old_generation wrong_clock
wrong_source wrong_endpoint duplicate_receipt unknown_id early_receipt late_receipt
receipt_for_block receipt_for_wait receipt_for_eviction wrong_content cap_zero
global_cap_zero unauthorized_drop oversize_branch reuse_busy wrong_owner_release
nonpositive_service cutoff_before_offer unknown_state overlap_ledger""".split()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def check_config(offers, n, cutoff, caps, pool, policy, authorized, first, rest):
    need(len(set(offers)) == len(offers), "duplicate_offer")
    need(sorted(offers) == list(range(n)), "missing_offer")
    need(all(i < cutoff for i in offers), "cutoff_before_offer")
    need(all(caps[b] > 0 for b in LANES), "cap_zero")
    need(pool is None or pool > 0, "global_cap_zero")
    need(policy in ("coupled", "reject-new", "latest"), "policy")
    need(policy == "coupled" or authorized, "unauthorized_drop")
    need(first > 0 and rest > 0, "nonpositive_service")


def capacity(queues, caps):
    need(all(len(queues[b]) <= caps[b] for b in LANES), "oversize_branch")


def allocate(refs, i, holders):
    need(i not in refs and bool(holders), "reuse_busy")
    refs[i] = set(holders)


def release(refs, i, branch):
    need(i in refs and branch in refs[i], "wrong_owner_release")
    refs[i].remove(branch)
    if not refs[i]:
        del refs[i]


def receipt(branch, i, t):
    return (branch, i, SOURCE, GENERATION, DOMAIN, ROLES[branch], f"unit:{i}", t)


def validate_receipts(events, n, cutoff, done):
    observed = {}
    for b, i, src, g, clock, role, content, tick in events:
        need(b in LANES, "wrong_branch")
        need(0 <= i < n, "unknown_id")
        need(g == GENERATION, "old_generation")
        need(clock == DOMAIN, "wrong_clock")
        need(src == SOURCE, "wrong_source")
        need(role == ROLES[b], "wrong_endpoint")
        need(content == f"unit:{i}", "wrong_content")
        key = (b, i)
        need(key not in observed, "duplicate_receipt")
        need(tick <= cutoff, "late_receipt")
        need(tick >= i + 1, "early_receipt")
        need(key in done, "unowned_receipt")
        need(tick >= done[key], "early_receipt")
        observed[key] = tick
    return observed


def partition(groups, n):
    need(set(groups) == set(STATES), "unknown_state")
    need(sorted(i for row in groups.values() for i in row) == list(range(n)),
         "overlap_ledger")


def percentile(values, p):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[(len(ordered) * p + 99) // 100 - 1]


def ranks(values):
    return [percentile(values, p) for p in (50, 95)]


def simulate(policy, first, rest, pool=None, missing=False, n=8,
             cutoff=8, slow_cap=2, deadline_f=1, deadline_s=4, allow_s_loss=False):
    caps = {"F": 1, "S": slow_cap}
    offers = list(range(n))
    check_config(offers, n, cutoff, caps, pool, policy, allow_s_loss, first, rest)
    q, active = {b: [] for b in LANES}, {b: None for b in LANES}
    admitted = {b: [] for b in LANES}
    rejected = {b: [] for b in LANES}
    evicted = {b: [] for b in LANES}
    blocked = []
    begins, done, refs = {}, {}, {}
    peak = {b: [0, 0] for b in LANES}
    maximum, saturation, admissions = 0, [], []
    s_started = False
    for tick in range(cutoff + 1):
        # Release completions first, then one fresh deadline-bound offer, then dispatch.
        for b in LANES:
            if active[b] is not None and active[b][1] == tick:
                i, _ = active[b]
                done[b, i] = tick
                release(refs, i, b)
                active[b] = None
        if tick < n:
            if pool is not None and len(refs) == pool:
                blocked.append(tick)
                saturation.append([tick, sorted(refs)])
            elif policy == "coupled" and any(len(q[b]) == caps[b] for b in LANES):
                blocked.append(tick)
            else:
                recipients = []
                for b in LANES:
                    if len(q[b]) == caps[b]:
                        need(b == "S" and allow_s_loss, "unauthorized_drop")
                        if policy == "latest":
                            old = q[b].pop(0)
                            evicted[b].append(old)
                            release(refs, old, b)
                        else:
                            rejected[b].append(tick)
                            continue
                    q[b].append(tick)
                    admitted[b].append(tick)
                    recipients.append(b)
                if recipients:
                    allocate(refs, tick, recipients)
                    admissions.append(tick)
        capacity(q, caps)
        for b in LANES:
            peak[b][0] = max(peak[b][0], len(q[b]))
        maximum = max(maximum, len(refs))
        for b in LANES:
            if tick < cutoff and active[b] is None and q[b]:
                i = q[b].pop(0)
                width = 1 if b == "F" else (rest if s_started else first)
                s_started |= b == "S"
                begins[b, i] = tick
                active[b] = (i, tick + width)
            peak[b][1] = max(peak[b][1], len(q[b]) + (active[b] is not None))
        need({(b, i) for i, bs in refs.items() for b in bs}
             == {(b, i) for b in LANES for i in q[b]}
             | {(b, active[b][0]) for b in LANES if active[b] is not None}, "refs")
        need(pool is None or maximum <= pool, "pool")
    stamps = [receipt(b, i, t) for (b, i), t in done.items()
              if not (missing and (b, i) == ("F", 5))]
    observed = validate_receipts(stamps, n, cutoff, done)
    out = {"admitted_source": admissions, "pool_high": maximum,
           "pool_full_trace": saturation, "end_refs": [[i, sorted(refs[i])] for i in sorted(refs)]}
    for b in LANES:
        proven = sorted(i for c, i in observed if c == b)
        model_done = sorted(i for c, i in done if c == b)
        groups = {"proven": proven, "blocked": blocked[:], "rejected": rejected[b],
                  "evicted": evicted[b], "active": [] if active[b] is None else [active[b][0]],
                  "queued": q[b], "unverified": sorted(set(model_done) - set(proven))}
        partition(groups, n)
        need(sorted(set(admitted[b]) | set(blocked) | set(rejected[b])) == offers, "admission")
        ages = [observed[b, i] - i for i in proven]
        waits = [begins[b, i] - i for i in proven]
        limit = deadline_f if b == "F" else deadline_s
        out[b] = groups | {
            "admitted": admitted[b], "model_completed": model_done,
            "age_p": ranks(ages), "wait_p": ranks(waits),
            "age_by_id": list(zip(proven, ages)), "wait_by_id": list(zip(proven, waits)),
            "timely": sum(v <= limit for v in ages),
            "late": sum(v > limit for v in ages),
            "queue_peak_before_dispatch": peak[b][0], "live_peak_after_dispatch": peak[b][1],
        }
    return out


def evidence():
    cases = {"healthy": simulate("coupled", 1, 1),
             "coupled": simulate("coupled", 5, 2),
             "isolated": simulate("reject-new", 5, 2, allow_s_loss=True),
             "latest": simulate("latest", 5, 2, allow_s_loss=True),
             "shared_pool": simulate("reject-new", 5, 2, pool=2, allow_s_loss=True),
             "missing_receipt": simulate("reject-new", 5, 2, missing=True, allow_s_loss=True)}
    nd = ni = nr = 0
    for cap, extension, n, deadline in itertools.product(
            range(1, 6), range(1, 6), range(1, 7), range(1, 7)):
        s = simulate("coupled", n + extension, 1, n=n, cutoff=n,
                     slow_cap=cap, deadline_f=deadline)
        # Independent count: one active plus cap waiting, none returned in-window.
        need(s["admitted_source"] == list(range(min(n, 1 + cap))), "demand grid")
        need(s["F"]["timely"] == min(n, 1 + cap) and not s["S"]["proven"],
             "demand endpoints")
        nd += 1
    for n, cap, first, policy in itertools.product(
            range(1, 7), range(1, 6), (1, 2, 4, 8), ("reject-new", "latest")):
        s = simulate(policy, first, 2, n=n, cutoff=n, slow_cap=cap, allow_s_loss=True)
        # Independent no-backpressure expectation: every unit arrives and finishes at i+1.
        need(s["F"]["age_by_id"] == [(i, 1) for i in range(n)], "independence grid")
        ni += 1
    for seq, p in itertools.product(itertools.product(range(4), repeat=3), (1, 50, 95)):
        # Independent inverse cumulative count, no indexing or sorted data.
        expected = next(k for k in range(4) if sum(x <= k for x in seq) * 100 >= p * len(seq))
        need(percentile(seq, p) == expected, "rank grid")
        nr += 1
    need(ranks([]) == [None, None], "empty scope")
    return {"schema": "lv087.slow-consumer.v1", "unit": "virtual-step", "cutoff": 8,
            "scope": [SOURCE, GENERATION, DOMAIN], "cases": cases,
            "grids": {"demand": nd, "independent": ni, "rank": nr}}


def reject(name):
    valid = receipt("F", 0, 1)
    done = {("F", 0): 1}
    config = ([0, 1], 2, 8, {"F": 1, "S": 2}, None, "coupled", False, 1, 1)
    configs = {"duplicate_offer": (0, [0, 0]), "missing_offer": (0, [0]),
               "cap_zero": (3, {"F": 1, "S": 0}), "global_cap_zero": (4, 0),
               "nonpositive_service": (7, 0), "cutoff_before_offer": (2, 1)}
    receipt_edits = {"wrong_branch": (0, "other"), "old_generation": (3, 3),
                     "wrong_clock": (4, "different-clock"), "wrong_source": (2, "other"),
                     "wrong_endpoint": (5, "queue-pop"), "unknown_id": (1, 8),
                     "early_receipt": (7, 0), "late_receipt": (7, 9),
                     "wrong_content": (6, "unit:7")}
    unowned = {"receipt_for_block": ("coupled", "F", "blocked", 3),
               "receipt_for_wait": ("isolated", "S", "queued", 6),
               "receipt_for_eviction": ("latest", "S", "evicted", 1)}
    try:
        if name in configs:
            i, v = configs[name]
            args = list(config)
            args[i] = v
            check_config(*args)
        elif name == "unauthorized_drop":
            simulate("latest", 5, 2)
        elif name in receipt_edits:
            i, v = receipt_edits[name]
            event = list(valid)
            event[i] = v
            validate_receipts([event], 8, 8, done)
        elif name == "duplicate_receipt":
            validate_receipts([valid, valid], 8, 8, done)
        elif name in unowned:
            policy_case, b, role, i = unowned[name]
            policy = {"coupled": "coupled", "isolated": "reject-new", "latest": "latest"}[policy_case]
            c = simulate(policy, 5, 2, allow_s_loss=policy_case != "coupled")
            need(i in c[b][role], "misconstructed negative")
            model_done = {(branch, j): 1 for branch in LANES for j in c[branch]["model_completed"]}
            validate_receipts([receipt(b, i, 8)], 8, 8, model_done)
        elif name == "oversize_branch":
            capacity({"F": [], "S": [0, 1, 2]}, config[3])
        elif name == "reuse_busy":
            allocate({0: {"S"}}, 0, ["F"])
        elif name == "wrong_owner_release":
            release({0: {"S"}}, 0, "F")
        else:
            groups = dict.fromkeys(STATES, ())
            groups["queued"] = [0]
            if name == "unknown_state":
                groups["gone"] = []
            else:
                groups["proven"] = [0]
            partition(groups, 1)
    except ValueError as exc:
        expected = "unowned_receipt" if name in unowned else name
        if str(exc) == expected:
            print("REJECT " + name)
            return 231 + NEGATIVES.index(name)
        raise
    raise RuntimeError("negative was accepted: " + name)


def main(argv):
    if argv == ["--evidence"]:
        print(json.dumps(evidence(), sort_keys=True, separators=(",", ":")))
        return 0
    if len(argv) == 2 and argv[0] == "--reject" and argv[1] in NEGATIVES:
        return reject(argv[1])
    raise SystemExit("usage: --evidence | --reject NAME")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
