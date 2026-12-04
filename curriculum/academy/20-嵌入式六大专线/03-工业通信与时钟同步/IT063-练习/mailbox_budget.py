from dataclasses import dataclass, replace
from itertools import permutations, product

PERIOD, OPEN, CLOSE, HOST = 20, 12, 18, 4


@dataclass(frozen=True)
class Request:
    key: tuple[str,int]
    seq: int
    ready: int
    due: int
    parts: tuple[int,int,int] | None
    host: int


@dataclass(frozen=True)
class Receipt:
    key: tuple[str,int]
    at: int
    value: str


def reserve(requests,cycles):
    if cycles <= 0 or len({r.key for r in requests}) != len(requests) or len({
            r.seq for r in requests}) != len(requests):
        raise ValueError("invalid replay identity or duration")
    notices, bookings, pending = {}, {}, []
    for r in sorted(requests,key=lambda item:(item.ready,item.seq)):
        if r.ready < 0 or r.due < r.ready or r.host <= 0:
            raise ValueError("invalid request contract")
        if r.parts is None:
            notices[r.key] = "UNKNOWN_COST"
            continue
        if min(r.parts) < 0 or sum(r.parts) <= 0:
            raise ValueError("invalid service cost")
        duration = sum(r.parts)
        if duration > CLOSE-OPEN:
            notices[r.key] = "EXCEEDS_EMPTY_WINDOW"
        elif r.host > HOST:
            notices[r.key] = "EXCEEDS_HOST_BUDGET"
        else:
            pending.append((r,duration))
    for i in range(cycles):
        cursor,end,units = PERIOD*i+OPEN,PERIOD*i+CLOSE,HOST
        later = []
        for row,length in pending:
            start = max(cursor,row.ready)
            if start+length <= min(end,row.due) and row.host <= units:
                cursor = start+length
                units -= row.host
                bookings[row.key] = start,cursor,i
                notices[row.key] = "BOOKED"
            else:
                later.append((row,length))
        pending = later
    for row,_ in pending:
        notices[row.key] = "UNSERVED_BY_DEADLINE" if row.due <= PERIOD*cycles else "DEFERRED"
    return notices,bookings


def evidence(request,slot,observations):
    if slot is None:
        return "NO_BOOKING"
    correct = {r for r in observations if r.key == request.key}
    if not correct:
        return "COMPLETION_UNPROVED"
    if len(correct) > 1:
        return "RECEIPT_CONFLICT"
    row = next(iter(correct))
    if row.at < slot[1]:
        return "TIME_CONFLICT"
    return "CONFIRMED_IN_TIME" if row.at <= request.due else "CONFIRMED_LATE"


def main():
    fixed = 0
    def eq(got,want):
        nonlocal fixed
        assert got == want,(got,want)
        fixed += 1

    def invalid(fn,message):
        nonlocal fixed
        try:
            fn()
        except ValueError as err:
            assert str(err) == message,str(err)
            fixed += 1
        else:
            raise AssertionError("expected invalid teaching input")

    first = Request(("first",1),0,10,19,(2,0,2),3)
    mid = Request(("middle",1),1,11,48,(1,1,1),2)
    small = Request(("short",1),2,11,18,(1,0,1),1)
    miss = Request(("missed",1),3,16,17,(1,0,1),1)
    wide = Request(("too-wide",1),4,1,70,(4,1,2),1)
    cpu = Request(("host-only",1),5,0,70,(1,0,0),5)
    unknown = Request(("unknown",1),6,0,70,None,1)
    rows = [first,mid,small,miss,wide,cpu,unknown]
    state,slots = reserve(rows,2)
    eq(slots,{first.key:(12,16,0),small.key:(16,18,0),mid.key:(32,35,1)})
    eq(state,{first.key:"BOOKED",mid.key:"BOOKED",small.key:"BOOKED",
              miss.key:"UNSERVED_BY_DEADLINE",wide.key:"EXCEEDS_EMPTY_WINDOW",
              cpu.key:"EXCEEDS_HOST_BUDGET",unknown.key:"UNKNOWN_COST"})
    eq(reserve(rows[::-1],2),(state,slots))
    eq(reserve(rows,1)[0][mid.key],"DEFERRED")
    eq(reserve([replace(first,parts=(3,0,3),due=18)],1)[1][first.key],(12,18,0))
    eq(reserve([replace(first,ready=17,due=39,host=1,parts=(1,0,1))],2)[1][first.key],(32,34,1))
    host_gate = [replace(first,parts=(1,0,1),host=4),replace(mid,parts=(1,0,0),host=1)]
    eq(reserve(host_gate,2)[1][mid.key],(32,33,1))
    eq(evidence(first,slots[first.key],[]),"COMPLETION_UNPROVED")
    good = Receipt(first.key,17,"tea-record")
    eq(evidence(first,slots[first.key],[good,good]),"CONFIRMED_IN_TIME")
    eq(evidence(first,slots[first.key],[replace(good,at=19)]),"CONFIRMED_IN_TIME")
    eq(evidence(first,slots[first.key],[replace(good,at=20)]),"CONFIRMED_LATE")
    eq(evidence(first,slots[first.key],[replace(good,at=15)]),"TIME_CONFLICT")
    eq(evidence(first,slots[first.key],[replace(good,key=("first",0))]),"COMPLETION_UNPROVED")
    eq(evidence(first,slots[first.key],[good,replace(good,value="conflicting")]),"RECEIPT_CONFLICT")
    eq(evidence(wide,None,[replace(good,key=wide.key)]),"NO_BOOKING")
    invalid(lambda: reserve(rows+[first],2),"invalid replay identity or duration")
    invalid(lambda: reserve([replace(first,due=9)],1),"invalid request contract")
    invalid(lambda: reserve([replace(first,parts=(1,0,-1))],1),"invalid service cost")

    count = 0
    for ready,local_cost,host,deadline in product(range(10,20),range(1,9),range(1,7),(16,18,21,40)):
        row = replace(first,ready=ready,due=max(ready,deadline),parts=(local_cost,0,0),host=host)
        s,b = reserve([row],2)
        possible = []
        for cycle in range(2):
            allowed = set(range(cycle*PERIOD+OPEN,cycle*PERIOD+CLOSE))
            for t in allowed:
                covered = set(range(t,t+local_cost))
                if host <= HOST and t >= ready and t+local_cost <= row.due and covered <= allowed:
                    possible.append((t,t+local_cost,cycle))
        assert b.get(first.key) == (min(possible) if possible else None)
        count += 1
    print("SYNTHETIC ONLY; no frame serialization, devices, clocks, or network access")
    print("mailbox reservations:",slots)
    print(f"PASS: {fixed} fixed checks and {count} resource/window contrasts")


if __name__ == "__main__":
    main()
