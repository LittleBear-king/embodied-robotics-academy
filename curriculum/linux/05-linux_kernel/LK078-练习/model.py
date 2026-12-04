"""Synthetic runtime-PM vote/lease ledger; does not operate a device."""
import json
from pathlib import Path


def nat(x):
    return type(x) is int and x >= 0


def replay(initial, delay, last_busy, events):
    if initial not in ("active","suspended") or not nat(delay) or not nat(last_busy):
        raise ValueError("initial paper state")
    state = initial
    now = last_busy
    tickets = {}
    spent = set()
    log = []
    for e in events:
        if not isinstance(e,(list,tuple)) or len(e)<2 or not nat(e[0]) or e[0]<now:
            raise ValueError("nonmonotonic or invalid paper event")
        now, action, *args = e
        if action in ("get-sync","resume-get","start","finish","put"):
            expected = 2 if action in ("get-sync","resume-get") else 1
            if (len(args)!=expected or type(args[0]) is not str or not args[0]
                    or (expected==2 and type(args[1]) is not bool)):
                raise ValueError("ticket event shape")
            ticket = args[0]
            if action in ("get-sync","resume-get"):
                if ticket in spent:
                    decision = "reused-id"
                else:
                    spent.add(ticket)
                    if args[1]:
                        tickets[ticket]="usable"
                        state="active"
                        decision="acquired"
                    elif action=="get-sync":
                        tickets[ticket]="debt"
                        decision="debt"
                    else:
                        decision="no-ticket"
            elif ticket not in tickets:
                decision="absent"
            elif action=="put":
                if tickets[ticket]=="busy":
                    decision="in-flight"
                else:
                    tickets.pop(ticket)
                    decision="put"
            elif action=="start":
                if tickets[ticket]=="usable" and state=="active":
                    tickets[ticket]="busy"
                    decision="started"
                else:
                    decision="no-work-permit"
            elif tickets[ticket]=="busy":
                tickets[ticket]="usable"
                last_busy=now
                decision="finished"
            else:
                decision="no-in-flight"
        elif action=="auto":
            if len(args)!=3 or not nat(args[0]) or any(type(v) is not bool for v in args[1:]):
                raise ValueError("autosuspend shape")
            children, policy, callback = args
            if state!="active":
                decision="already-suspended"
            elif tickets:
                decision="held"
            elif children:
                decision="child"
            elif not policy:
                decision="policy"
            elif now-last_busy<delay:
                decision="delay"
            elif not callback:
                decision="callback"
            else:
                state="suspended"
                decision="suspended"
        else:
            raise ValueError("unknown event")
        log.append((now,decision,state,len(tickets),last_busy))
    return state, tuple(sorted(tickets.items())), log


def main():
    data=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(replay(**data),ensure_ascii=False))


if __name__=="__main__":
    main()
