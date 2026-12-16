from collections import deque
import sqlite3


def replay(policy):
    arrivals = dict(enumerate("ABCDEFG"))
    waiting = deque()
    current = None
    finish = None
    result = []

    def begin(tick, name, arrived):
        nonlocal current, finish
        current = (name, arrived, tick)
        finish = tick + 4

    for tick in range(13):
        if current is not None and finish == tick:
            name, arrived, start = current
            result.append((name, "done", tick, start - arrived))
            current = None
            if waiting:
                name, arrived = waiting.popleft()
                begin(tick, name, arrived)
        if tick in arrivals:
            name = arrivals[tick]
            if current is None:
                begin(tick, name, tick)
            elif not waiting:
                waiting.append((name, tick))
            elif policy == "fifo":
                result.append((name, "rejected", tick, None))
            else:
                previous, _ = waiting.popleft()
                result.append((previous, "replaced", tick, None))
                waiting.append((name, tick))
        if len(waiting) > 1:
            raise RuntimeError("capacity broken")
    if waiting or current:
        raise RuntimeError("unfinished")
    return result


def main():
    oracle = {
        "fifo": [("A","done",4,0), ("B","done",8,3),
                 ("C","rejected",2,None), ("D","rejected",3,None),
                 ("E","done",12,4), ("F","rejected",5,None), ("G","rejected",6,None)],
        "latest": [("A","done",4,0), ("B","replaced",2,None),
                   ("C","replaced",3,None), ("D","done",8,1), ("E","replaced",5,None),
                   ("F","replaced",6,None), ("G","done",12,2)],
    }
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE terminal (policy, name, state, tick, wait,"
                   "PRIMARY KEY (policy,name))")
        for policy, expected in oracle.items():
            db.executemany("INSERT INTO terminal VALUES (?, ?, ?, ?, ?)",
                           [(policy, *row) for row in replay(policy)])
            got = db.execute("SELECT name,state,tick,wait FROM terminal "
                             "WHERE policy=? ORDER BY name", (policy,)).fetchall()
            if got != expected:
                raise RuntimeError(f"{policy}: {got}")
            total, done, lost, wait = db.execute(
                "SELECT COUNT(*), SUM(state='done'), SUM(state!='done'), MAX(wait) "
                "FROM terminal WHERE policy=?", (policy,)).fetchone()
            if (total, done, lost, wait) != (7, 3, 4, 4 if policy == "fifo" else 2):
                raise RuntimeError("ledger totals")
            print(f"{policy}: terminal={total} done={done} lost={lost} max_done_wait={wait}")
            print(" ".join(f"{name}:{state}@{tick}" for name, state, tick, _ in got))
    print("actual deque + SQLite terminal audit, all ticks synthetic, no device")


if __name__ == "__main__":
    main()
