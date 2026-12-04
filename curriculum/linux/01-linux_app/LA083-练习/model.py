from pathlib import Path
import json


def status(row):
    if row.get("kind") != "sample":
        return "kind"
    val = row.get("quantity")
    if type(val) is not int or not 0 <= val <= 9:
        return "quantity"
    return "accepted"


def build(rows, mode):
    outcome = [status(row) for row in rows]
    events = []
    for result, row in zip(outcome, rows):
        event = {"result": result}
        if mode == "full-copy":
            # Deliberately incorrect, purely synthetic negative control; never emit it.
            event.update(row)
        events.append(event)
    return outcome, events


def check(results, events):
    failed = []
    if len(results) != len(events):
        failed.append("count")
    for index, (expected, event) in enumerate(zip(results, events)):
        if set(event) != {"result"}:
            failed.append(f"{index}:fields")
        if event.get("result") != expected:
            failed.append(f"{index}:result")
    return failed


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    case = load()
    for mode in case["modes"]:
        results, events = build(case["examples"], mode)
        failed = check(results, events)
        print(f"{mode}: outcome={results} events={len(events)} verdict={'reject' if failed else 'paper-pass'} failed={failed}")
