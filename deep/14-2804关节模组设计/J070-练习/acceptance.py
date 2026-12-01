"""Paper review of transcript and upper-budget labels, not firmware."""
import json
from pathlib import Path

ALLOWED = {
    "unknown": {"unknown", "position_ready_on_paper", "fault_pending"},
    "position_ready_on_paper": {"position_ready_on_paper", "unknown", "fault_pending"},
    "fault_pending": {"fault_pending", "review_logged"},
    "review_logged": {"unknown", "fault_pending"},
}
STAGES = {"acquire", "compute", "archive"}


def check_trace(rows, expected_session):
    if not rows:
        return ("no_log",)
    previous, last = None, None
    for r in rows:
        if r["session"] != expected_session:
            return ("wrong_session",)
        i = r["event"]
        if type(i) is not int or i < 0 or (last is not None and i <= last):
            return ("event_order_unverified",)
        state = r["stage"]
        if state not in ALLOWED or (previous is None and state != "unknown"):
            return ("bad_initial_or_stage",)
        if previous is not None and state not in ALLOWED[previous]:
            return ("invalid_transition", previous, state)
        previous, last = state, i
    return ("sequence_consistent_on_paper",)


def upper_budget(upper, deadline):
    if set(upper) != STAGES or type(deadline) is not int or deadline <= 0:
        return ("budget_unverified", None)
    if any(type(x) is not int or x < 0 for x in upper.values()):
        return ("budget_unverified", None)
    slack = deadline - sum(upper.values())
    return ("paper_margin" if slack > 0 else
            "paper_zero_margin" if slack == 0 else "paper_overrun", slack)


def review(rows, session, upper, deadline):
    return {"log": check_trace(rows, session), "timing": upper_budget(upper, deadline),
            "firmware_and_device_release": "not_evaluated"}


def load():
    return json.loads(Path(__file__).with_name("纸面日志.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    fixture = load()
    print("PAPER ONLY. No firmware or release.")
    print(review(fixture["log"], fixture["session"], fixture["upper_ticks"], fixture["deadline_ticks"]))
