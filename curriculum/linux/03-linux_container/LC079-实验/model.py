"""Static version ledger, not a snapshot or backup tool."""
import json
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def evaluate(sources, commits, captures):
    roles = {"catalog","objects"}
    if set(sources) != roles or not set(captures) <= roles:
        raise ValueError("bad roles")
    def check(rows):
        times, names = set(), set()
        for tick, generation in rows:
            if type(tick) is not int or tick < 0 or type(generation) is not str or not generation:
                raise ValueError("bad row")
            if tick in times or generation in names:
                raise ValueError("ambiguous row")
            times.add(tick)
            names.add(generation)
    for rows in [*sources.values(), commits]:
        check(rows)
    if any(type(t) is not int or t < 0 for t in captures.values()):
        raise ValueError("bad capture time")
    if set(captures) != roles:
        return ("unknown:missing_capture", None)
    selected = [max((row for row in sources[r] if row[0] < captures[r]),default=None)
                for r in ("catalog","objects")]
    if None in selected:
        return ("unknown:missing_image", None)
    if selected[0][1] != selected[1][1]:
        return ("mismatch", tuple(row[1] for row in selected))
    generation = selected[0][1]
    tick = next((t for t,g in commits if g==generation),None)
    if tick is None or tick >= min(captures.values()):
        return ("matched:commit_unproven", generation)
    if tick < max(row[0] for row in selected):
        return ("conflict:commit_precedes_data", generation)
    return ("matched:committed", generation)

if __name__ == "__main__":
    d=load()
    for name,c in d["captures"].items():
        print(name,*evaluate(d["sources"],d["commits"],c))
    print("real_snapshot_restore=NOT_RUN")
