"""Offline synthetic driver lifecycle audit. No kernel or power interfaces."""
import json
from pathlib import Path


def posint(x):
    return type(x) is int and x > 0


def replay(device, epoch, events):
    if type(device) is not str or not device or not posint(epoch):
        raise ValueError("starting identity")
    phase, intent = "open", None
    resource = bound = True
    jobs, used, log = set(), set(), []
    for e in events:
        if not isinstance(e,(list,tuple)) or len(e)!=4:
            raise ValueError("event shape")
        action, dev, era, value = e
        if type(dev) is not str or not dev or not posint(era):
            raise ValueError("event identity")
        if action in ("submit","finish"):
            if type(value) is not str or not value:
                raise ValueError("job shape")
        elif action == "begin":
            if value not in ("detach","shutdown"):
                raise ValueError("intent")
        elif action not in ("quiesce","shutdown","release","unbind","probe","publish") or type(value) is not bool:
            raise ValueError("witness shape")
        expected = epoch+1 if action=="probe" else epoch
        if dev != device or era != expected:
            result = "identity"
        elif phase == "terminal":
            result = "terminal"
        elif action == "submit":
            if phase != "open":
                result = "closed"
            elif value in used:
                result = "duplicate"
            else:
                used.add(value)
                jobs.add(value)
                result = "accepted"
        elif action == "finish":
            if value not in jobs:
                result = "no-job"
            else:
                jobs.remove(value)
                result = "finished"
        elif action == "begin":
            if phase != "open":
                result = "stage"
            else:
                phase,intent,result = "blocked",value,"begin"
        elif action == "quiesce":
            if phase != "blocked":
                result = "stage"
            elif jobs:
                result = "busy"
            elif not value:
                result = "unproved"
            else:
                phase,result = "quiet","quiesce"
        else:
            expected_gate = {
                "shutdown":("quiet","shutdown"),"release":("quiet","detach"),
                "unbind":("released","detach"),"probe":("unbound","detach"),
                "publish":("prepared","detach"),
            }
            if expected_gate[action] != (phase,intent):
                result = "stage"
            elif not value:
                result = "unproved"
            else:
                result=action
                if action == "shutdown":
                    phase="terminal"
                elif action == "release":
                    phase,resource="released",False
                elif action == "unbind":
                    phase,bound="unbound",False
                elif action == "probe":
                    phase,epoch,resource,bound="prepared",era,True,True
                    used.clear()
                else:
                    phase,intent="open",None
        log.append((action,result,phase,epoch,bound,resource,tuple(sorted(jobs))))
    return (phase,epoch,bound,resource,tuple(sorted(jobs))),log


def main():
    d=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(replay(**d),ensure_ascii=False))


if __name__=="__main__":
    main()
