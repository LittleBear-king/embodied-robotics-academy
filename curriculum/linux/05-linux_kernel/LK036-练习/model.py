import json
from pathlib import Path


def simulate(tasks, end, quantum, mode):
    remaining, slots, trace = {}, {}, []
    ready = {}
    for tick in range(end):
        for name, arrival, rank, service in tasks:
            if tick == arrival:
                ready.setdefault(rank, []).append(name)
                remaining[name], slots[name] = service, quantum
        ranks = [rank for rank,line in ready.items() if line]
        if not ranks:
            trace.append(None)
            continue
        line = ready[max(ranks)]
        who = line[0]
        trace.append(who)
        remaining[who] -= 1
        slots[who] -= 1
        if remaining[who] == 0:
            line.pop(0)
        elif mode == "rr" and slots[who] == 0:
            line.append(line.pop(0))
            slots[who] = quantum
    pending = {name:n for name,n in remaining.items() if n}
    return trace,pending


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    d = load()
    for mode in d["modes"]:
        seq,pending=simulate(d["tasks"],d["window"],d["quantum"],mode)
        print(f"{mode}: timeline={''.join(x or '-' for x in seq)} pending={pending}")
