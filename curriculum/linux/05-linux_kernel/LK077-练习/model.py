"""Paper state machine. No interfaces to kernel, devices, or power controls."""
import json
from pathlib import Path

STEPS = ("ordinary-child","ordinary-parent","late-child","late-parent","noirq-child","noirq-parent")


def simulate(attempt, prepared, drained, callbacks, wake, restore_failure):
    if type(attempt) is not int or attempt < 1 or type(prepared) is not bool or type(drained) is not bool:
        raise ValueError("attempt/gate shape")
    if type(callbacks) is not list or len(callbacks)!=6 or any(type(v) is not bool for v in callbacks):
        raise ValueError("callback shape")
    if restore_failure not in (None,"entry",*STEPS):
        raise ValueError("restore label")
    if wake is not None:
        if (type(wake) is not dict or set(wake)!={"attempt","boundary"}
                or type(wake["attempt"]) is not int or wake["attempt"] < 1
                or type(wake["boundary"]) is not int or not 0 <= wake["boundary"] <= 7):
            raise ValueError("witness shape")

    def matches(i):
        return wake is not None and wake["attempt"]==attempt and wake["boundary"]==i

    if not prepared:
        return "prepare-block",False,[],[],[],True
    trail=["entry"]
    restored=[]
    waiting=trail.copy()
    entered=False
    if matches(0):
        decision="cancel"
    elif not drained:
        decision="drain-block"
    else:
        for i, step in enumerate(STEPS,1):
            if matches(i-1):
                decision="cancel"
                break
            if not callbacks[i-1]:
                decision="blocked-"+step
                break
            trail.append(step)
            waiting.append(step)
        else:
            entered=not matches(6)
            decision="wake-after" if entered and matches(7) else "cancel" if not entered else "sleep"
    if decision=="sleep":
        return decision,entered,trail,restored,waiting,False
    while waiting:
        item=waiting[-1]
        if item==restore_failure:
            break
        restored.append(waiting.pop())
    return decision,entered,trail,restored,waiting,not waiting


def main():
    data=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(simulate(**data)))


if __name__=="__main__":
    main()
