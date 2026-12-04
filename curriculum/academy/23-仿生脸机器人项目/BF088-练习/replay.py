"""No live adapter, output only to the caller's supplied text stream."""
import json
import sys
from pathlib import Path

FIXTURE = Path(__file__).with_name("fixture.json")


def run(args, read_bytes):
    if list(args) not in ([], ["--offline"]):
        return {"state": "REFUSED_ROUTE"}, 2
    try:
        raw = read_bytes()
    except OSError:
        return {"state": "READ_FAILED"}, 2
    try:
        data = json.loads(raw.decode("utf-8"))
        if type(data) is not dict or set(data) != {"schema", "rows"} or data["schema"] != "paper-only-v1":
            raise ValueError("schema")
        rows = data["rows"]
        if type(rows) is not list or not 1 <= len(rows) <= 20:
            raise ValueError("rows")
        prior = -1
        for row in rows:
            if (type(row) is not list or len(row) != 2 or
                    any(type(n) is not int for n in row) or
                    not prior < row[0] <= 100 or not -10 <= row[1] <= 10):
                raise ValueError("row")
            prior = row[0]
    except (UnicodeError, ValueError, RecursionError):
        return {"state": "INVALID_RECORD"}, 2
    return {"state": "PAPER_ONLY", "count": len(rows),
            "span": rows[-1][0] - rows[0][0],
            "values": [row[1] for row in rows]}, 0


def main(argv=None, output=None):
    args = sys.argv[1:] if argv is None else argv
    out = sys.stdout if output is None else output
    result, status = run(args, FIXTURE.read_bytes)
    print(json.dumps(result, sort_keys=True), file=out)
    return status


if __name__ == "__main__":
    sys.exit(main())
