"""Finite paper schedule, not a kernel trace decoder or a causal model."""
import json
from pathlib import Path

FIXTURE = Path(__file__).with_name("cases.json")

def _tick(v):
    return type(v) is int

def _name(v):
    return isinstance(v, str) and bool(v.strip())

def evaluate(window, runs, markers):
    l, u = window
    if not (_tick(l) and _tick(u) and l < u):
        raise ValueError("window")
    groups = {}
    cpu_groups = {}
    for task, cpu, start, end in runs:
        if not (_name(task) and _tick(cpu) and cpu >= 0 and _tick(start)
                and _tick(end) and l <= start < end <= u):
            raise ValueError("run")
        groups.setdefault(task, []).append((start, end, cpu))
        cpu_groups.setdefault(cpu, []).append((start, end, task))

    for partition in (groups, cpu_groups):
        for entries in partition.values():
            entries.sort()
            if any(a[1] > b[0] for a, b in zip(entries, entries[1:])):
                raise ValueError("overlap")

    by_task = {}
    seen = set()
    for mid, task, src, dst, t in markers:
        if not (_name(mid) and _name(task) and _tick(src) and _tick(dst)
                and src >= 0 and dst >= 0 and src != dst and _tick(t) and l <= t < u):
            raise ValueError("marker")
        if mid in seen:
            raise ValueError("duplicate marker id")
        seen.add(mid)
        by_task.setdefault(task, []).append((t, mid, src, dst))

    changes = []
    for task, entries in sorted(groups.items()):
        for (s0, e0, c0), (s1, e1, c1) in zip(entries, entries[1:]):
            if c0 != c1:
                changes.append({"task": task, "source_end": e0,
                                "target_start": s1, "src": c0, "dst": c1,
                                "unobserved_gap": s1-e0})

    evidence = []
    for task, proposals in sorted(by_task.items()):
        entries = groups.get(task, [])
        for t, mid, src, dst in sorted(proposals):
            before = [r for r in entries if r[1] <= t]
            after = [r for r in entries if r[0] >= t]
            lo = before[-1] if before else None
            hi = after[0] if after else None
            if any(r[0] < t < r[1] for r in entries):
                status = "marker_inside_running"
            elif lo is None or hi is None:
                status = "missing_endpoint"
            elif (lo[2], hi[2]) != (src, dst):
                status = "nearest_cpu_mismatch"
            elif sum(lo[1] <= t2 <= hi[0] for t2, *_ in proposals) != 1:
                status = "ambiguous_markers"
            else:
                status = "paired"
            evidence.append({"id": mid, "task": task, "status": status,
                             "marker_to_seen_run": hi[0]-t if status == "paired" else None})
    return {"changes": changes, "markers": evidence}

def report():
    samples = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return {name: evaluate(**data) for name, data in samples.items()}

if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, ensure_ascii=False))
